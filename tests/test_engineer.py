import engineer
from slipthrough.tables import KINDS


def suite(caught, rejected=0.0):
    return {"caught": {k: [caught] for k in KINDS}, "rejected": rejected}


def verdict(e, c, e_rej=0.0, c_rej=0.0):
    return engineer.compare({"x": [suite(e, e_rej)]}, {"x": [suite(c, c_rej), suite(c, c_rej)]})["verdict"]


def test_verdicts():
    assert verdict(.8, .5) == "engineers did better"
    assert verdict(.5, .8) == "Claude did better"
    assert verdict(.8, .5, e_rej=.2) == "trade-off"
    assert verdict(.5, .8, c_rej=.2) == "trade-off"
    assert verdict(.5, .8, e_rej=.2) == "Claude did better"
    assert verdict(.5, .5) == "no clear difference"


def test_reading_checks(tmp_path):
    f = tmp_path / "checks.sql"
    f.write_text("-- intro\n\n-- check: a\ncount(*) > 0; \n-- a note\n\n-- check: b\navg(x)\n  < 3 -- why\n")
    assert engineer.read_suite(f) == [{"name": "a", "sql": "count(*) > 0\n"}, {"name": "b", "sql": "avg(x)\n  < 3 -- why\n"}]


def test_pack_does_not_give_the_damage_away():
    text = (engineer.README + engineer.ABOUT + engineer.CHECK).lower()
    for word in ("swapped", "duplicate", "stale", "rounded", "slipthrough", "recoded", "shifted", "zeroed"):
        assert word not in text
