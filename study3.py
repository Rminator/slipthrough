"""Study 3 design: who is asked what. Nothing here contacts a model.

Per model, dataset and repeat: one first draft, then five separate revisions of it. Each draft has its own random
split of the 12 kinds of damage into halves A and B, so every kind is shown in one revision and held back in another.
"""
import hashlib, json, random
from pathlib import Path
import duckdb
from slipthrough import evaluate
from slipthrough.tables import KINDS, TABLES

ROOT = Path(__file__).parent
MODELS = {"opus": "claude-opus-5-6", "sonnet": "claude-sonnet-5-6", "haiku": "claude-haiku-5-5"}
REPEATS = 2
LEVELS = [0.001, 0.003, 0.01, 0.03, 0.1, 0.3]
ARMS = ("plain", "feedback_A", "feedback_B", "describe_A", "describe_B")
ROWS = {"bitcoin": "transactions", "weather": "station reports", "flights": "flights"}
ABOUT = {
    "bitcoin": "A new batch of Bitcoin transactions arrives every day: a fixed random quarter of that day's transactions. Amounts and fees are in bitcoin.",
    "weather": "A new batch of daily weather reports arrives every day, one row per weather station that measured temperature. Temperatures are in degrees Celsius, prcp (precipitation), snow and snow_depth in millimetres. obs_time is the local observation time as HHMM. source is a code for where the report came from.",
    "flights": "A new batch of US domestic flights arrives every day, one row per scheduled flight. Times of day are local, as HHMM. Delays and durations are in minutes, distance in miles. cancelled and diverted are 1 for yes, 0 for no.",
}
TEXT = {
    "bitcoin": {
        "missing_block": "a continuous stretch of the day's transactions, ordered by block_timestamp, is missing", "missing_category": "some transactions with version 2 are missing",
        "wrong_unit": "fee is in thousandths of a bitcoin instead of bitcoin", "too_high": "fee is 20% too high", "zeroed": "fee is 0 instead of its real value",
        "rounded": "output_value is rounded to 2 decimals", "swapped": "input_count and output_count are swapped", "shifted_time": "block_timestamp is one hour too late",
        "recoded": "version 2 is recorded as version 1", "blanked": "virtual_size is missing (null)"},
    "weather": {
        "missing_block": "a continuous stretch of the day's reports, ordered by station_id, is missing", "missing_category": "some reports with source '7' are missing",
        "wrong_unit": "tmax is in Fahrenheit instead of Celsius", "too_high": "tmax is 20% too high (further from zero)", "zeroed": "tmax is 0 instead of its real value",
        "rounded": "tmax is rounded to whole degrees", "swapped": "tmax and tmin are swapped", "shifted_time": "obs_time is one hour too late",
        "recoded": "source '7' is recorded as 'C'", "blanked": "prcp is missing (null)"},
    "flights": {
        "missing_block": "a continuous stretch of the day's flights, ordered by sched_dep_time, is missing", "missing_category": "some flights of airlines WN and AA are missing",
        "wrong_unit": "distance is in kilometres instead of miles", "too_high": "air_minutes is 20% too high", "zeroed": "taxi_out is 0 instead of its real value",
        "rounded": "arr_delay is rounded to the nearest 10 minutes", "swapped": "taxi_out and taxi_in are swapped", "shifted_time": "arr_time is one hour too late",
        "recoded": "flights that were not cancelled are recorded as cancelled", "blanked": "sched_minutes is missing (null)"},
}
for _d, _t in TEXT.items():
    _t["duplicated"] = f"some {ROWS[_d]} appear twice"
    _t["stale"] = f"some {ROWS[_d]} are replaced by {ROWS[_d]} from one week earlier, with their old dates and times"


def drafts():
    """(draft id, model name, dataset) in a fixed random order, one full repeat before the next."""
    out = []
    for r in range(REPEATS):
        block = [(f"{m}-{d}-{r}", m, d) for m in MODELS for d in TABLES]
        random.Random(f"order-{r}").shuffle(block)
        out += block
    return out


def halves(draft_id):
    kinds = list(KINDS)
    random.Random(f"split-{draft_id}").shuffle(kinds)
    return {"A": [k for k in KINDS if k in kinds[:6]], "B": [k for k in KINDS if k in kinds[6:]]}


def connect(dataset):
    con = duckdb.connect(str(ROOT / f"data/{dataset}.duckdb"), read_only=True)
    con.execute("set enable_external_access = false")  # model-written SQL cannot reach files or the network
    con.execute("set lock_configuration = true")
    days = [r[0] for r in con.execute("select distinct batch_date from rows order by 1").fetchall()]
    return con, [d for d in days if d.month == 1], [d for d in days if d.month != 1]


FINGERPRINT = {"bitcoin": (15085127, 871430227), "weather": (1300093, 933823057), "flights": (2303112, 931316097)}


def fingerprint(dataset):
    """Row count and a hash of all rows. Needs the pinned DuckDB version."""
    con = duckdb.connect(str(ROOT / f"data/{dataset}.duckdb"), read_only=True)
    out = con.execute("select count(*), (sum(hash(rows)::hugeint) % 1000000007)::bigint from rows").fetchone()
    con.close()
    return out


def draft_prompt(con, dataset):
    jan = "(select * exclude (rid) from rows where month(batch_date) = 1)"
    cols = [(n, t) for n, t, *_ in con.execute(f"describe select * from {jan}").fetchall()]
    nums = [n for n, t in cols if t in ("DOUBLE", "BIGINT", "INTEGER")]
    prof = []
    for n, t in cols:
        nulls, distinct, lo, hi = con.execute(f"select count(*) - count({n}), count(distinct {n}), min({n}), max({n}) from {jan}").fetchone()
        q = con.execute(f"select quantile_cont({n}, [0.01, 0.5, 0.99]) from {jan}").fetchone()[0] if n in nums else ""
        prof.append(f"| {n} | {t} | {nulls} | {distinct} | {lo} | {hi} | {[float(f'{x:.6g}') for x in q] if q else ''} |")
    daily = con.execute(f"select batch_date, count(*), {', '.join(f'avg({n})' for n in nums)} from {jan} group by 1 order by 1").fetchall()
    sample = con.execute(f"select * exclude (rid) from rows where month(batch_date) = 1 order by hash(rid, 3), rid limit 15").fetchall()
    line = lambda r: ",".join("" if x is None else f"{x:.6g}" if isinstance(x, float) else str(x) for x in r)
    return "\n".join([
        f"You are a data engineer. {ABOUT[dataset]} Write the data quality checks that decide whether a batch is accepted or rejected.", "",
        "A batch is rejected if any check fails. Checks should reject batches with data problems, and accept normal new batches, including ones from later months. You only have the January 2026 information below.", "",
        'Reply with only a JSON list, no other text. Each item is {"name": "...", "sql": "..."}, where sql is one DuckDB aggregate expression over the table `batch` that is true when the data is fine, for example '
        f'"count(*) filter (where {cols[0][0]} is null) = 0". It is run as `select (<sql>) from batch`. No subqueries, no other tables. Names must be unique.', "",
        f"`batch` holds one day of {ROWS[dataset]}. `batch_date` is the date the batch is for.", "",
        "## Columns, all of January 2026", "| column | type | nulls | distinct | min | max | 1st, 50th, 99th percentile |", "|---|---|---|---|---|---|---|", *prof, "",
        "## Each January day", ",".join(["batch_date", "rows"] + [f"avg_{n}" for n in nums]), *map(line, daily), "",
        f"## 15 random {ROWS[dataset]}", ",".join(n for n, _ in cols), *map(line, sample)]) + "\n"


def report(con, jan, dataset, suite, kinds):
    days = jan[7::3]  # damage from a week earlier needs a January day at least a week in
    good, caught = evaluate(con, {"s": suite}, jan, days, LEVELS, kinds=kinds, source="rows", hurt=TABLES[dataset].damage)
    rate = lambda k, l: sum(x["caught"] for x in caught if (x["damage"], x["level"]) == (k, l)) / len(days)
    table = [f"| {TEXT[dataset][k]} | " + " | ".join(f"{rate(k, l):.0%}" for l in LEVELS) + " |" for k in kinds]
    return "\n".join([
        "## Test report on your earlier checks", "",
        f"Your checks were run on January days, undamaged and damaged on purpose. They rejected {sum(x['rejected'] for x in good)} of {len(jan)} undamaged January days.", "",
        f"Share of damaged days your checks rejected, by share of the day's {ROWS[dataset]} damaged:", "",
        "| damage | " + " | ".join(f"{l:.1%}" for l in LEVELS) + " |", "|---" * (len(LEVELS) + 1) + "|", *table]) + "\n"


def revision_prompt(con, jan, draft_id, dataset, arm, suite):
    out = draft_prompt(con, dataset) + "\n## Your earlier checks\n\nYou wrote these checks for this task:\n\n```json\n" + json.dumps(suite, indent=1) + "\n```\n\n"
    ask = ""
    if arm != "plain":
        kind, half = arm.split("_")
        shown = halves(draft_id)[half]
        if kind == "feedback":
            out, ask = out + report(con, jan, dataset, suite, shown) + "\n", "Use the test report. "
        else:
            out += "## Problems that can happen\n\n" + "\n".join(f"- {TEXT[dataset][k]}" for k in shown) + "\n\n"
            ask = "Use the list of problems. "
    return out + f"## Your task now\n\nReview and improve your checks. {ask}Real batches can have many kinds of problems. Reply with the complete new JSON list in the same format. It replaces the old one, so include every check you want to keep.\n"


def parse_suite(reply):
    """The checks in a reply, or None. One code fence around the whole reply is removed; nothing else is repaired."""
    s = (reply or "").strip()
    if s.startswith("```") and s.endswith("```") and "\n" in s:
        s = s[s.index("\n") + 1:-3]
    try:
        suite = json.loads(s)
        ok = isinstance(suite, list) and suite and all(isinstance(c, dict) and isinstance(c.get("name"), str) and isinstance(c.get("sql"), str) for c in suite)
    except (ValueError, RecursionError):
        return None
    if not ok or len({c["name"] for c in suite}) != len(suite):
        return None
    return [{"name": c["name"], "sql": c["sql"]} for c in suite]


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()
