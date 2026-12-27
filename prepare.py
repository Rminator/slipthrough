"""Download the taxi files, build one table of daily batches, and write the AI prompt."""
import concurrent.futures as cf, json, urllib.request
from pathlib import Path
import duckdb

ROOT = Path(__file__).parent
URL = "https://d37ci6vzurychx.cloudfront.net/trip-data/"
MONTHS = ["2024-01", "2024-02", "2024-03", "2024-07"]

def fetch(m):
    f = ROOT / "data" / f"yellow_tripdata_{m}.parquet"
    if not f.exists():
        tmp = f.with_suffix(".part")
        urllib.request.urlretrieve(URL + f.name, tmp)
        tmp.rename(f)
    return m, f

def main():
    (ROOT / "data").mkdir(exist_ok=True)
    with cf.ThreadPoolExecutor(4) as ex:
        files = list(ex.map(fetch, MONTHS))
    con = duckdb.connect(str(ROOT / "data/trips.duckdb"))
    parts = " union all by name ".join(
        f"select * from '{f}' where strftime(tpep_pickup_datetime, '%Y-%m') = '{m}'" for m, f in files)
    con.execute(f"""create or replace table trips as select *, tpep_pickup_datetime::date batch_date, row_number() over () rid
                    from ({parts}) order by batch_date""")
    print(con.sql("select strftime(batch_date,'%Y-%m') m, count(distinct batch_date) as n_days, count(*) as n_trips from trips group by 1 order by 1"))
    cols = [(n, t) for n, t, *_ in con.execute("describe trips").fetchall() if n != "rid"]
    nums = [n for n, t in cols if t in ("DOUBLE", "BIGINT", "INTEGER")]
    jan = "trips where batch_date < date '2024-02-01'"
    daily = con.execute("select batch_date, count(*) n, " + ", ".join(
        f"round(avg({n}),4) avg_{n}" for n in nums) + f" from {jan} group by 1 order by 1").fetchall()
    head = ["batch_date", "rows"] + [f"avg_{n}" for n in nums]
    prof = []
    for n, t in cols:
        r = con.execute(f"select count(*)-count({n}), approx_count_distinct({n}), min({n}), max({n}) from {jan}").fetchone()
        q = con.execute(f"select quantile_cont({n},[0.01,0.5,0.99]) from {jan}").fetchone()[0] if n in nums else ""
        prof.append(f"| {n} | {t} | {r[0]} | {r[1]} | {r[2]} | {r[3]} | {q} |")
    sample = con.execute(f"select * exclude (rid) from (select * from {jan}) order by hash(rid) limit 15").fetchall()
    (ROOT / "checks/ai/PROMPT.md").write_text(f"""You are a data engineer. A new batch of NYC yellow taxi trips arrives every day. Write the data quality checks that decide whether a batch is accepted or rejected.

A batch is rejected if any check fails. Checks should reject batches with data problems, and accept normal new batches, including ones from later months. You only have the January 2024 information below.

Reply with only a JSON list, no other text. Each item is {{"name": "...", "sql": "..."}}, where sql is one DuckDB aggregate expression over the table `batch` that is true when the data is fine, for example "count(*) filter (where VendorID is null) = 0". It is run as `select (<sql>) from batch`. No subqueries, no other tables. Names must be unique.

`batch` holds one day of trips. `batch_date` is the date the batch is for.

## Columns, all of January 2024
| column | type | nulls | distinct (approx) | min | max | 1st, 50th, 99th percentile |
|---|---|---|---|---|---|---|
""" + "\n".join(prof) + "\n\n## Each January day\n" + ",".join(head) + "\n" +
        "\n".join(",".join(map(str, r)) for r in daily) + "\n\n## 15 random trips\n" + ",".join(n for n, _ in cols) + "\n" +
        "\n".join(",".join(map(str, r)) for r in sample) + "\n")
    con.close()

if __name__ == "__main__":
    main()
