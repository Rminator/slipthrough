import datetime as dt
import duckdb, pytest
from slipthrough import evaluate
from slipthrough.tables import BITCOIN, FLIGHTS, KINDS, VALUE_KINDS, WEATHER, Table

D = "2026-01-08"
N = 1000

MAKE = {
    "bitcoin": """select i rid, date '2026-01-01' + (i // 1000)::int batch_date, (date '2026-01-01' + (i // 1000)::int)::timestamp + to_seconds((i % 1000) * 80) block_timestamp,
        1 + (i % 10 < 7)::int "version", 1.0 + i / 7.0 output_value, 0.001 + (i % 5) / 1000.0 fee, 1 + i % 3 input_count, 4 + i % 2 output_count, 140 + i % 9 virtual_size from range(14000) t(i)""",
    "weather": """select i rid, date '2026-01-01' + (i // 1000)::int batch_date, date '2026-01-01' + (i // 1000)::int obs_date, 'S' || lpad((i % 1000)::varchar, 4, '0') station_id,
        case when i % 2 = 0 then '7' else 'S' end source, 700 + i % 50 obs_time, 10.5 + i % 20 tmax, 1.0 + i % 9 tmin, (i % 4)::double prcp from range(14000) t(i)""",
    "flights": """select i rid, date '2026-01-01' + (i // 1000)::int batch_date, 500 + (i % 1000) sched_dep_time, 1 + i % 2400 arr_time,
        case when i % 5 < 2 then 'WN' else 'DL' end airline, 200.0 + i % 90 distance, 60.0 + i % 30 air_minutes, 10.0 + i % 5 taxi_out, 4.0 + i % 3 taxi_in,
        (i % 9)::double - 20 arr_delay, (i % 50 = 0)::int::double cancelled, 90.0 sched_minutes from range(14000) t(i)""",
}
CASES = [(t, k) for t in (BITCOIN, WEATHER, FLIGHTS) for k in KINDS]

@pytest.fixture
def con():
    return duckdb.connect()

def q(c, s): return c.execute(s).fetchone()[0]

@pytest.mark.parametrize("table,kind", CASES, ids=lambda x: getattr(x, "name", x))
def test_damages_exactly_the_requested_share(con, table, kind):
    con.execute(f"create table rows as {MAKE[table.name]}")
    before, sums = q(con, "select sum(hash(rows)) from rows"), []
    for _ in range(2):
        assert table.damage(con, kind, D, 0.3) == 300
        sums.append(q(con, "select sum(hash(damaged)) from damaged"))
    assert sums[0] == sums[1] and q(con, "select sum(hash(rows)) from rows") == before
    size = {"missing_block": 700, "missing_category": 700, "duplicated": 1300}.get(kind, N)
    assert q(con, "select count(*) from damaged") == size
    assert q(con, f"select count(*) from damaged where batch_date <> date '{D}'") == 0
    day = f"(select * from rows where batch_date = date '{D}')"
    changed = q(con, f"select count(*) from (from damaged except from {day})")
    assert changed == (300 if kind in VALUE_KINDS or kind == "stale" else 0)
    if kind in VALUE_KINDS:
        cols = table.edits[kind][1]
        same = f"select * exclude ({', '.join(cols)}) from "
        assert q(con, f"select count(*) from ({same} damaged except {same} {day})") == 0  # no other column changes
        for c, v in cols.items():
            assert q(con, f"select count(*) from damaged d join (select rid, {v} v, {c} old from {day}) r using (rid) where d.{c} is distinct from r.v and d.{c} is distinct from r.old") == 0

def test_missing_rows_are_a_block_or_one_category(con):
    con.execute(f"create table rows as {MAKE['bitcoin']}")
    gone = f"from rows where batch_date = date '{D}' and rid not in (select rid from damaged)"
    BITCOIN.damage(con, "missing_block", D, 0.1)
    assert q(con, f"select max(rid) - min(rid) {gone}") == 99
    BITCOIN.damage(con, "missing_category", D, 0.1)
    assert q(con, f"select count(*) {gone} and version = 2") == 100

def test_refuses_what_it_cannot_do(con):
    con.execute(f"create table rows as {MAKE['weather']}")
    with pytest.raises(ValueError): WEATHER.damage(con, "missing_category", D, 0.6)
    with pytest.raises(ValueError): WEATHER.damage(con, "blanked", D, 0.0001)
    with pytest.raises(ValueError): WEATHER.damage(con, "nonsense", D, 0.1)
    with pytest.raises(ValueError): Table("x", "a", "true", {})

def test_evaluate_uses_the_table(con):
    con.execute(f"create table rows as {MAKE['weather']}")
    days = [dt.date(2026, 1, 8), dt.date(2026, 1, 9)]
    good, caught = evaluate(con, {"s": [{"name": "size", "sql": "count(*) = 1000"}]}, days, days[:1], [0.1], kinds=KINDS, source="rows", hurt=WEATHER.damage)
    assert not any(x["rejected"] for x in good) and len(good) == 2
    assert {x["damage"] for x in caught if x["caught"]} == {"missing_block", "missing_category", "duplicated"}
