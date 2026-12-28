import datetime as dt
import duckdb, pytest
import compare_tools, history_checks
from deequ_checks import to_sql
from slipthrough import failed_checks
from slipthrough.tables import KINDS


def suite(caught, rejected=0.0):
    return {"caught": {k: [caught] for k in KINDS}, "rejected": rejected}


@pytest.mark.parametrize("t,c,t_rej,c_rej,want", [
    (.8, .5, 0, 0, "tool did better"), (.5, .8, 0, 0, "Claude did better"), (.8, .5, .2, 0, "trade-off"),
    (.5, .8, 0, .2, "trade-off"), (.5, .8, .2, 0, "Claude did better"), (.5, .5, 0, 0, "no clear difference")])
def test_verdicts(t, c, t_rej, c_rej, want):
    assert compare_tools.compare({"x": suite(t, t_rej)}, {"x": [suite(c, c_rej)] * 2})["verdict"] == want


def test_choose_respects_the_budget_and_uses_a_metric_once():
    o = [("avg", 0, 1, .0005, {"a"}), ("avg", 0, 2, .0001, {"a"}), ("max", 0, 1, .0006, {"b"}), ("min", 0, 1, .5, {"a", "b", "c"})]
    assert [(x[0], x[3]) for x in history_checks.choose(o, .001)] == [("avg", .0001), ("max", .0006)]


def test_choose_prefers_a_single_limit_that_notices_more():
    o = [("avg", 0, 1, .0001, {"a"}), ("max", 0, 1, .00095, {"a", "b", "c"})]
    assert [x[0] for x in history_checks.choose(o, .001)] == ["max"]


def test_history_checks_accept_january_and_notice_big_errors():
    con = duckdb.connect()
    con.execute("""create table rows as select date '2026-01-01' + d::int as batch_date, d * 1000 + i as rid, 50 + (hash(d, i) % 1000) / 100.0::double as x,
                   chr(65 + (hash(i, d, 1) % 3)::int) as code from range(31) a(d), range(1000) b(i)""")
    jan = [dt.date(2026, 1, 1) + dt.timedelta(i) for i in range(31)]
    checks = history_checks.write(con, jan, .001)
    con.execute("create temp table batch as select * from rows where batch_date = date '2026-01-15'")
    assert not failed_checks(con, checks)
    for sql in ("select * replace (x * 1.8 + 32 as x) from batch", "select * replace (null as code) from batch", "select * from batch limit 500",
                "select * replace ('A' as code) from batch"):
        con.execute(f"create or replace temp table damaged as {sql}")
        assert failed_checks(con, checks, "damaged"), sql


def test_deequ_translation():
    con = duckdb.connect()
    con.execute("create table batch as select * from (values (1, 'a'), (2, 'b''c'), (null, null)) t(n, s)")
    ok = lambda code: con.execute(f"select ({to_sql(code)}) from batch").fetchone()[0]
    assert ok('.isContainedIn("s", Array("a", "b\'c"))') and not ok('.isContainedIn("s", Array("a"))')
    assert ok('.isContainedIn("s", Array("a"), _ >= 0.6, Some("It should be above 0.6!"))')
    assert not ok('.isComplete("n")') and ok('.isNonNegative("n")') and ok('.hasMax("n", _ == 2.0)')
    assert ok('.hasCompleteness("n", _ >= 0.66, Some("It should be above 0.66!"))') and not ok('.hasMean("n", _ == 2.0)')
    with pytest.raises(ValueError): to_sql('.somethingNew("n")')
