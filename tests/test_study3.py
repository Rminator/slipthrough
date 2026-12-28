import json, sys
from pathlib import Path
import numpy as np, pytest
sys.path.insert(0, str(Path(__file__).parent.parent))
import study3, study3_run, study3_score
from slipthrough.tables import KINDS, TABLES

GOOD = '[{"name": "a", "sql": "count(*) > 0"}]'

def test_design_is_balanced_and_fixed():
    d = study3.drafts()
    assert len(d) == 18 == len({x[0] for x in d}) and len(study3_run.calls()) == 108 and d == study3.drafts()
    for i, *_ in d:
        h = study3.halves(i)
        assert len(h["A"]) == len(h["B"]) == 6 and set(h["A"]) | set(h["B"]) == set(KINDS)
    assert set(study3.TEXT) == set(TABLES) and all(set(t) == set(KINDS) for t in study3.TEXT.values())

@pytest.mark.parametrize("reply,ok", [(GOOD, True), (f"```json\n{GOOD}\n```", True), ("Here: " + GOOD, False), ("[]", False), (None, False),
    ('[{"name": "a"}]', False), ('[{"name": "a", "sql": "1"}, {"name": "a", "sql": "2"}]', False)])
def test_parse_suite(reply, ok):
    assert bool(study3.parse_suite(reply)) == ok

def result(**k):
    return json.dumps({"type": "result", "result": GOOD, "num_turns": 1, "modelUsage": {"m": {}}, "usage": {"output_tokens": 5}, **k})

def test_read_reply():
    assert study3_run.read_reply(result(), "m")["status"] == "ok"
    assert study3_run.read_reply(result(), "other")["status"] == "error"
    assert study3_run.read_reply(result(result="no"), "m")["status"] == "invalid"
    assert study3_run.read_reply(result(stop_reason="refusal"), "m")["status"] == "invalid"
    with pytest.raises(study3_run.Stop): study3_run.read_reply(result(api_error="usage_limit_reached"), "m")
    paid = json.dumps({"type": "rate_limit_event", "rate_limit_info": {"isUsingOverage": True}})
    assert study3_run.read_reply(paid + "\n" + result(), "m")["paid_credits"]

def test_run_resumes_retries_and_stops(tmp_path, monkeypatch):
    class Con:
        def close(self): pass
    monkeypatch.setattr(study3_run, "connect", lambda d: (Con(), [], []))
    monkeypatch.setattr(study3_run, "draft_prompt", lambda c, d: d)
    monkeypatch.setattr(study3_run, "revision_prompt", lambda c, j, i, d, arm, suite: f"{i} {arm} {len(suite)}")
    seen = []
    def fake(model, prompt):
        seen.append(prompt)
        r = {"status": "invalid" if "describe_B" in prompt else "ok", "text": GOOD, "paid_credits": False}
        return r
    log = study3_run.Log(tmp_path / "r.jsonl")
    assert not study3_run.run(log, 4, "v", fake)
    log = study3_run.Log(tmp_path / "r.jsonl")  # a fresh start continues where the last stopped
    assert len(log.ok) == 4 and study3_run.run(log, 10**6, "v", fake)
    assert len(seen) == 18 * 5 + 18 * study3_run.TRIES and log.suite(study3_run.calls()[5][0]) == []
    log = study3_run.Log(tmp_path / "e.jsonl")
    with pytest.raises(study3_run.Stop): study3_run.run(log, 99, "v", lambda m, p: {"status": "error", "text": "", "paid_credits": False})
    log = study3_run.Log(tmp_path / "p.jsonl")
    with pytest.raises(study3_run.Stop): study3_run.run(log, 99, "v", lambda m, p: {"status": "ok", "text": GOOD, "paid_credits": True})

def fake_scores(shown, held, rise=0.0):
    out = {}
    for i, *_ in study3.drafts():
        h = study3.halves(i)
        s = {a: {"rejected": 0.0, "caught": {k: [0.3] * 6 for k in KINDS}} for a in study3.ARMS}
        for a in ("feedback_A", "feedback_B"):
            s[a] = {"rejected": rise, "caught": {k: [0.3 + (shown if k in h[a[-1]] else held)] * 6 for k in KINDS}}
        out[i] = s
    return out

def test_analysis_recovers_known_effects():
    r = study3_score.analyse(fake_scores(0.4, 0.06))
    c = r["comparisons"]
    assert np.isclose(c["feedback: shown minus held back"]["mean"], 0.34) and np.isclose(c["feedback: held back minus plain"]["mean"], 0.06)
    assert np.isclose(c["describe: shown minus plain"]["mean"], 0) and np.isclose(c["feedback minus describe, shown"]["mean"], 0.4)
    assert r["rules"] == {"1 main claim": True, "2 carry-over": "supported", "3 no hidden cost": True, "4 holds everywhere": True}
    r = study3_score.analyse(fake_scores(0.05, 0.01, rise=0.2))["rules"]
    assert r == {"1 main claim": False, "2 carry-over": "small", "3 no hidden cost": False, "4 holds everywhere": True}
