import duckdb, pytest
from slipthrough import DAMAGE, UNSEEN, failed_by_suite, damage, evaluate, failed_checks, smallest_reliable

D = "2024-01-08"

@pytest.fixture
def con():
    c = duckdb.connect()
    c.execute("""create table trips as select i rid, date '2024-01-01' + (i // 1000)::int batch_date,
      (date '2024-01-01' + (i // 1000)::int)::timestamp + to_seconds((i % 1000) * 80) tpep_pickup_datetime,
      1.0 + i % 7 trip_distance, 10.0 + i % 5 fare_amount, (i % 2)::double tip_amount, 1 + i % 2 payment_type,
      1 + i % 9 PULocationID, 100 + i % 9 DOLocationID,
      (date '2024-01-01' + (i // 1000)::int)::timestamp + to_seconds((i % 1000) * 80 + 600) tpep_dropoff_datetime from range(14000) t(i)""")
    return c

def q(c, s): return c.execute(s).fetchone()[0]

def test_missing_chunk_is_contiguous(con):
    assert damage(con, "missing_chunk", D, 0.1) == 100
    assert q(con, "select count(*) from damaged") == 900
    assert q(con, f"select max(rid) - min(rid) from trips where batch_date='{D}' and rid not in (select rid from damaged)") == 99

@pytest.mark.parametrize("kind,col,factor", [("wrong_unit", "trip_distance", 1.609344), ("shifted", "fare_amount", 1.2)])
def test_scaled_columns(con, kind, col, factor):
    damage(con, kind, D, 0.03)
    r = con.execute(f"select d.{col} / t.{col} from damaged d join trips t using (rid) where d.{col} <> t.{col}").fetchall()
    assert len(r) == 30 and all(abs(x[0] - factor) < 1e-9 for x in r)
    assert q(con, "select count(*) from damaged") == 1000

def test_stale_keeps_old_dates_and_size(con):
    damage(con, "stale", D, 0.3)
    assert q(con, "select count(*) from damaged") == 1000
    assert q(con, "select count(*) from damaged where tpep_pickup_datetime::date = batch_date - 7") == 300

@pytest.mark.parametrize("kind", DAMAGE + UNSEEN)
def test_repeatable_and_source_untouched(con, kind):
    before = q(con, "select sum(hash(trips)) from trips")
    sums = []
    for _ in range(2):
        damage(con, kind, D, 0.1, seed=3); sums.append(q(con, "select sum(hash(damaged)) from damaged"))
    assert sums[0] == sums[1] and before == q(con, "select sum(hash(trips)) from trips")

def test_refuses_no_op_damage(con):
    with pytest.raises(ValueError): damage(con, "shifted", D, 0.0001)

def test_null_and_broken_checks_fail_without_hiding_others(con):
    con.execute("create temp table batch as select * from trips")
    s = [{"name": "ok", "sql": "count(*) > 0"}, {"name": "null", "sql": "max(null::int) > 0"}]
    assert failed_checks(con, s) == {"null"}
    assert failed_checks(con, s + [{"name": "broken", "sql": "avg(nope) > 0"}]) == {"null", "broken"}

def test_catch_ignores_checks_already_failing(con):
    s = {"s": [{"name": "always_fails", "sql": "count(*) < 0"}]}
    good, caught = evaluate(con, s, [__import__("datetime").date(2024, 1, 8)], [__import__("datetime").date(2024, 1, 8)], [0.1])
    assert good[0]["rejected"] and not any(x["caught"] for x in caught)

def test_smallest_reliable():
    assert smallest_reliable({0.1: 1, 0.01: 0.8, 0.001: 0.5}) == 0.01
    assert smallest_reliable({0.1: 0.5, 0.01: 1}) is None

@pytest.mark.parametrize("kind,changed", [("swapped_zones", "d.PULocationID = t.DOLocationID and d.DOLocationID = t.PULocationID"),
    ("zero_tip", "d.tip_amount = 0 and t.tip_amount > 0"), ("recoded_payment", "d.payment_type = 2 and t.payment_type = 1"),
    ("late_dropoff", "d.tpep_dropoff_datetime = t.tpep_dropoff_datetime + interval 1 hour")])
def test_unseen_damage_changes_exactly_the_right_rows(con, kind, changed):
    damage(con, kind, D, 0.1)
    assert q(con, f"select count(*) from damaged d join trips t using (rid) where {changed}") == 100
    assert q(con, "select count(*) from (from damaged except from trips)") == 100
    assert q(con, "select count(*) from damaged") == 1000

def test_duplicated(con):
    damage(con, "duplicated", D, 0.1)
    assert q(con, "select count(*) from damaged") == 1100 and q(con, "select count(distinct rid) from damaged") == 1000

def test_refuses_more_damage_than_possible(con):
    with pytest.raises(ValueError): damage(con, "zero_tip", D, 0.6)

def test_failed_by_suite_matches_one_by_one(con):
    con.execute("create temp table batch as select * from trips")
    s = {"a": [{"name": "x", "sql": "count(*) < 0"}, {"name": "y", "sql": "avg(nope) > 0"}], "b": [{"name": "z", "sql": "count(*) < 0"}, {"name": "ok", "sql": "count(*) > 0"}]}
    assert failed_by_suite(con, s) == {k: failed_checks(con, v) for k, v in s.items()} == {"a": {"x", "y"}, "b": {"z"}}
