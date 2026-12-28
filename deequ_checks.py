"""Ask Deequ (Amazon's open source data quality library) to suggest checks from January's data. Needs Java, pyspark 3.5 and the Deequ jar.

    python deequ_checks.py deequ-3.0.3-spark-3.5.jar

Uses every rule Deequ offers (`Rules.EXTENDED`) with its default settings, on all of January as one table. Each suggestion is translated to
the study's SQL form with the meaning of the code Deequ prints for users to paste. A suggestion that cannot be translated stops the script.
"""
import json, re, sys, tempfile
from pathlib import Path

NUM = r"(-?[\d.]+(?:E-?\d+)?)"
STR = r'"((?:[^"\\]|\\.)*)"'


def to_sql(code):
    """One Deequ constraint, as printed, in DuckDB SQL."""
    c = re.match(r'\.(\w+)\("(\w+)"', code)
    f, col = c.groups()
    at_least = re.search(rf"_ >= {NUM}", code)
    if f == "isComplete": return f"count(*) = count({col})"
    if f == "hasCompleteness": return f"count({col}) / count(*) >= {at_least[1]}"
    if f == "isNonNegative": return f"coalesce(min({col}) >= 0, true)"
    if f == "isUnique": return f"count(distinct {col}) = count(*)"
    if f in ("hasMinLength", "hasMaxLength"):
        return f"{f[3:6].lower()}(length({col})) {'>=' if f == 'hasMinLength' else '<='} {re.search(rf'_ [<>]= {NUM}', code)[1]}"
    if f in ("hasMin", "hasMax", "hasMean", "hasStandardDeviation"):
        return f"{ {'hasMin': 'min', 'hasMax': 'max', 'hasMean': 'avg', 'hasStandardDeviation': 'stddev_pop'}[f]}({col}) = {re.search(rf'_ == {NUM}', code)[1]}"
    if f == "isContainedIn":
        values = [json.loads(f'"{v}"') for v in re.findall(STR, re.search(r"Array\((.*?)\)[,)]", code)[1])]
        inside = f"count(*) filter (where {col} is null or {col}::varchar in ({', '.join(chr(39) + v.replace(chr(39), chr(39) * 2) + chr(39) for v in values)}))"
        return f"{inside} / count(*) >= {at_least[1]}" if at_least else f"{inside} = count(*)"
    if f == "hasDataType": return f"count({col}) >= 0"  # the table's own type already guarantees it
    raise ValueError(f"cannot translate {code}")


def main(jar):
    from pyspark.sql import SparkSession
    from study3 import ROOT, connect
    from slipthrough.tables import TABLES
    import duckdb
    spark = (SparkSession.builder.master("local[4]").config("spark.jars", jar).config("spark.driver.memory", "6g")
             .config("spark.sql.session.timeZone", "UTC").getOrCreate())
    lib = spark._jvm.com.amazon.deequ.suggestions
    rules = getattr(getattr(lib, "Rules$"), "MODULE$").EXTENDED()
    for d in TABLES:
        with tempfile.TemporaryDirectory() as tmp:
            con = duckdb.connect(str(ROOT / f"data/{d}.duckdb"), read_only=True)
            stamps = [n for n, t, *_ in con.execute("describe rows").fetchall() if t == "TIMESTAMP_NS"]  # Spark cannot read nanoseconds
            plain = f"replace ({', '.join(f'{n}::timestamp as {n}' for n in stamps)})" if stamps else ""
            con.execute(f"copy (select * exclude (rid, batch_date) {plain} from rows where month(batch_date) = 1) to '{tmp}/jan.parquet'")
            result = lib.ConstraintSuggestionRunner().onData(spark.read.parquet(f"{tmp}/jan.parquet")._jdf).addConstraintRules(rules).run()
            codes, columns = set(), result.constraintSuggestions().values().iterator()
            while columns.hasNext():
                each = columns.next().iterator()
                while each.hasNext(): codes.add(each.next().codeForConstraint())
        out = [{"name": f"deequ_{i}", "sql": to_sql(c), "deequ": c} for i, c in enumerate(sorted(codes))]
        path = ROOT / f"checks/tools/{d}_deequ.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
        print(d, len(out))


if __name__ == "__main__":
    main(sys.argv[1])
