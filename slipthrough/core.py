"""Damage a day of data by a known amount, and see which checks notice."""
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import duckdb

DAMAGE = ("missing_chunk", "wrong_unit", "stale", "shifted")
UNSEEN = ("duplicated", "swapped_zones", "zero_tip", "late_dropoff", "recoded_payment")
# For these, only some trips can carry the damage.
ELIGIBLE = {"zero_tip": "tip_amount > 0", "late_dropoff": "tpep_dropoff_datetime is not null",
            "recoded_payment": "payment_type = 1"}


def load_suite(path):
    """A suite is a JSON list of {"name": ..., "sql": ...}."""
    suite = json.loads(Path(path).read_text())
    names = [c["name"] for c in suite]
    if len(set(names)) != len(names):
        raise ValueError(f"duplicate check names in {path}")
    return suite


def failed_checks(con, suite, table="batch"):
    """Names of checks that are not true for `table`. NULL and SQL errors count as failed."""
    if not suite:
        return set()
    try:
        row = con.execute(f"select {', '.join('(' + c['sql'] + ')' for c in suite)} from {table}").fetchone()
        return {c["name"] for c, ok in zip(suite, row) if ok is not True}
    except duckdb.Error:  # one bad check breaks the combined query, so run them one by one
        failed = set()
        for c in suite:
            try:
                rows = con.execute(f"select ({c['sql']}) from {table}").fetchall()
                ok = len(rows) == 1 and rows[0][0] is True
            except duckdb.Error:
                ok = False
            if not ok:
                failed.add(c["name"])
        return failed


def damage(con, kind, day, level, seed=0, source="trips", out="damaged"):
    """Create table `out`: `day` from `source` with a share `level` of its rows damaged.

    `source` needs batch_date, a unique row id `rid`, and the columns being damaged.
    Returns the number of rows damaged.
    """
    n = con.execute(f"select count(*) from {source} where batch_date = ?", [day]).fetchone()[0]
    k = round(n * level)
    if not 0 < k <= n:
        raise ValueError(f"level {level} damages {k} of {n} rows")
    base = f"(select * from {source} where batch_date = date '{day}')"
    able = ELIGIBLE.get(kind, "true")
    if con.execute(f"select count(*) from {base} where {able}").fetchone()[0] < k:
        raise ValueError(f"fewer than {k} trips on {day} can carry {kind}")
    pick = f"(select rid from {base} where {able} order by hash(rid, {seed}), rid limit {k})"
    if kind == "missing_chunk":
        start = con.execute("select (hash(?, ?) % ?)::bigint", [str(day), seed, n - k + 1]).fetchone()[0]
        sql = f"""select * exclude (_n) from (select *, row_number() over (order by tpep_pickup_datetime, rid) - 1 _n
                  from {base}) where _n < {start} or _n >= {start + k}"""
    elif kind == "wrong_unit":
        sql = f"select * replace (case when rid in {pick} then trip_distance * 1.609344 else trip_distance end as trip_distance) from {base}"
    elif kind == "shifted":
        sql = f"select * replace (case when rid in {pick} then fare_amount * 1.2 else fare_amount end as fare_amount) from {base}"
    elif kind == "stale":
        old = f"(select * from {source} where batch_date = date '{day}' - 7)"
        have = con.execute(f"select count(*) from {old}").fetchone()[0]
        if have < k:
            raise ValueError(f"only {have} older rows for {day}, need {k}")
        sql = f"""select * from {base} where rid not in {pick} union all
                  select * replace (date '{day}' as batch_date) from (select * from {old} order by hash(rid, {seed}), rid limit {k})"""
    elif kind == "duplicated":
        sql = f"select * from {base} union all select * from {base} where rid in {pick}"
    elif kind == "swapped_zones":
        sql = f"select * replace (case when rid in {pick} then DOLocationID else PULocationID end as PULocationID, case when rid in {pick} then PULocationID else DOLocationID end as DOLocationID) from {base}"
    elif kind == "zero_tip":
        sql = f"select * replace (case when rid in {pick} then 0 else tip_amount end as tip_amount) from {base}"
    elif kind == "late_dropoff":
        sql = f"select * replace (case when rid in {pick} then tpep_dropoff_datetime + interval 1 hour else tpep_dropoff_datetime end as tpep_dropoff_datetime) from {base}"
    elif kind == "recoded_payment":
        sql = f"select * replace (case when rid in {pick} then 2 else payment_type end as payment_type) from {base}"
    else:
        raise ValueError(f"unknown damage {kind!r}")
    con.execute(f"create or replace temp table {out} as {sql}")
    return k


def failed_by_suite(con, suites, table="batch"):
    """Like failed_checks for several suites, running each distinct expression once.

    Groups of 60 per query: planning time grows faster than the number of expressions."""
    pool = {sql: str(i) for i, sql in enumerate(dict.fromkeys(c["sql"] for v in suites.values() for c in v))}
    todo = [{"name": n, "sql": sql} for sql, n in pool.items()]
    bad = set().union(*(failed_checks(con, todo[i:i + 60], table) for i in range(0, len(todo), 60)))
    return {s: {c["name"] for c in v if pool[c["sql"]] in bad} for s, v in suites.items()}


def _one_day(con, suites, day, kinds, levels, seed, source, hurt):
    con = con.cursor()  # own temp tables, so days can run side by side
    con.execute(f"create or replace temp table batch as select * from {source} where batch_date = ?", [day])
    clean = failed_by_suite(con, suites)
    good = [{"suite": s, "day": str(day), "rejected": bool(f), "failed": sorted(f)} for s, f in clean.items()]
    caught = []
    for kind in kinds:
        for level in levels:
            hurt(con, kind, day, level, seed, source)
            for s, bad in failed_by_suite(con, suites, "damaged as batch").items():
                new = bad - clean[s]
                caught.append({"suite": s, "day": str(day), "damage": kind, "level": level,
                               "caught": bool(new), "failed": sorted(new)})
    con.close()
    return good, caught


def evaluate(con, suites, good_days, damage_days, levels, seed=0, workers=4, kinds=DAMAGE,
             source="trips", hurt=damage):
    """Return (good, caught): one row per suite and day, and per suite, day, damage and level.

    `damage_days` must be among `good_days`. `hurt` makes the damaged table (see `damage`); for other
    datasets pass `tables.Table.damage` with that dataset's `source`.
    """
    hit = set(damage_days)
    if not hit <= set(good_days):
        raise ValueError("damage_days must be among good_days")
    with ThreadPoolExecutor(workers) as ex:
        parts = list(ex.map(lambda d: _one_day(con, suites, d, kinds if d in hit else (), levels, seed, source, hurt), good_days))
    return [x for g, _ in parts for x in g], [x for _, c in parts for x in c]


def smallest_reliable(rates, need=0.8):
    """rates: {level: catch rate}. Lowest level from which every rate is at least `need`, or None."""
    best = None
    for level in sorted(rates, reverse=True):
        if rates[level] < need:
            break
        best = level
    return best
