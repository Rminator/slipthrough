"""Score study 3 once all replies are in: `python study3_score.py`. Rules: DESIGN_STUDY3.md."""
import json, sys
from collections import defaultdict
import numpy as np
from slipthrough import evaluate, failed_by_suite
from slipthrough.tables import KINDS, TABLES
from study3 import ARMS, LEVELS, ROOT, connect, drafts, halves

BOOT, SEED = 5000, 2030


def baselines(con, jan):
    """Two rule-based suites made from January alone, with no knowledge of the damage."""
    cols = [(n, t) for n, t, *_ in con.execute("describe select * exclude (rid, batch_date) from rows").fetchall()]
    nums = [n for n, t in cols if t in ("DOUBLE", "BIGINT", "INTEGER")]
    simple = [{"name": "not_empty", "sql": "count(*) > 0"}]
    for n, t in cols:
        nulls, lo, hi, distinct = con.execute(f"select count(*) - count({n}), min({n}), max({n}), count(distinct {n}) from rows where month(batch_date) = 1").fetchone()
        if not nulls: simple.append({"name": f"no_nulls_{n}", "sql": f"count(*) = count({n})"})
        if n in nums:
            pad = (hi - lo) / 2  # January's range, widened by half on each side
            simple.append({"name": f"range_{n}", "sql": f"coalesce(min({n}) >= {lo - pad!r} and max({n}) <= {hi + pad!r}, true)"})
        elif t == "VARCHAR" and distinct <= 30:
            vals = [r[0] for r in con.execute(f"select distinct {n} from rows where month(batch_date) = 1 and {n} is not null order by 1").fetchall()]
            simple.append({"name": f"known_{n}", "sql": f"count(*) filter (where {n} not in ({', '.join(repr(v) for v in vals)})) = 0"})
    m = {"rows": "count(*)"}
    for n, _ in cols: m |= {f"nulls_{n}": f"avg(({n} is null)::int)", f"distinct_{n}": f"count(distinct {n})"}
    for n in nums: m |= {f"mean_{n}": f"avg({n})", f"median_{n}": f"median({n})"}
    rows = con.execute(f"select {', '.join(m.values())} from rows where month(batch_date) = 1 group by batch_date").fetchall()
    stat = []
    for (name, sql), v in zip(m.items(), zip(*rows)):
        v = np.array([x for x in v if x is not None], float)
        pad = 3 * v.std(ddof=1) + 1e-9 * max(1, abs(v.mean()))
        stat.append({"name": name, "sql": f"{sql} between {float(v.mean() - pad)!r} and {float(v.mean() + pad)!r}"})
    return {"simple": simple, "stat_k3": stat}


def score_dataset(dataset, suites, n_damage_days=15):
    """{suite: {"checks", "removed", "rejected", "caught": {kind: [rate per level]}}}"""
    con, jan, later = connect(dataset)
    suites = suites | baselines(con, jan)
    bad = defaultdict(set)
    for d in jan:
        con.execute("create or replace temp table batch as select * from rows where batch_date = ?", [d])
        for s, f in failed_by_suite(con, suites).items():
            if s != "stat_k3": bad[s] |= f  # its limits come from January, so some January days fail by design
    kept = {s: [c for c in v if c["name"] not in bad[s]] for s, v in suites.items()}
    have, week = set(jan + later), (jan[1] - jan[0]) * 7
    use = [d for d in later if d - week in have]
    dmg = [use[i * (len(use) - 1) // (n_damage_days - 1)] for i in range(n_damage_days)]
    good, caught = evaluate(con, kept, later, dmg, LEVELS, kinds=KINDS, source="rows", hurt=TABLES[dataset].damage)
    hits, rej = defaultdict(int), defaultdict(int)
    for x in caught: hits[x["suite"], x["damage"], x["level"]] += x["caught"]
    for x in good: rej[x["suite"]] += x["rejected"]
    con.close()
    return {s: {"checks": len(kept[s]), "removed": sorted(bad[s]), "rejected": rej[s] / len(later),
                "caught": {k: [hits[s, k, l] / len(dmg) for l in LEVELS] for k in KINDS}} for s in kept}


def contrasts(scores):
    """Arrays of draft x kind, one per comparison, plus the rise in good days rejected per draft."""
    c = lambda d, arm: np.array([np.mean(scores[d][arm]["caught"][k]) for k in KINDS])
    out, rej = defaultdict(list), defaultdict(list)
    for d in scores:
        half, plain = halves(d), c(d, "plain")
        in_a = np.array([k in half["A"] for k in KINDS])
        for a in ("feedback", "describe"):
            A, B = c(d, f"{a}_A"), c(d, f"{a}_B")
            shown, held = np.where(in_a, A, B), np.where(in_a, B, A)
            out[f"{a}: shown minus held back"].append(shown - held)
            out[f"{a}: held back minus plain"].append(held - plain)
            out[f"{a}: shown minus plain"].append(shown - plain)
            rej[a].append((scores[d][f"{a}_A"]["rejected"] + scores[d][f"{a}_B"]["rejected"]) / 2 - scores[d]["plain"]["rejected"])
        out["feedback minus describe, shown"].append(out["feedback: shown minus plain"][-1] - out["describe: shown minus plain"][-1])
    return {k: np.array(v) for k, v in out.items()}, {k: np.array(v) for k, v in rej.items()}


def interval(y):
    """Percentile 95% interval, resampling drafts and kinds of damage."""
    rng = np.random.default_rng(SEED)
    b = [y[np.ix_(rng.integers(0, y.shape[0], y.shape[0]), rng.integers(0, y.shape[1], y.shape[1]))].mean() for _ in range(BOOT)]
    return [float(x) for x in np.percentile(b, [2.5, 97.5])]


def analyse(scores):
    y, rej = contrasts(scores)
    res = {k: {"mean": float(v.mean()), "interval": interval(v)} for k, v in y.items()}
    gap, carry = res["feedback: shown minus held back"], res["feedback: held back minus plain"]
    part = lambda i: {p: float(y["feedback: shown minus held back"][[d.split("-")[i] == p for d in scores]].mean()) for p in sorted({d.split("-")[i] for d in scores})}
    by = {"model": part(0), "dataset": part(1)}
    rules = {"1 main claim": gap["mean"] >= 0.10 and gap["interval"][0] > 0,
             "2 carry-over": "supported" if carry["mean"] >= 0.05 and carry["interval"][0] > 0 else "small" if carry["interval"][1] < 0.10 else "inconclusive",
             "3 no hidden cost": bool(rej["feedback"].mean() <= 0.05),
             "4 holds everywhere": all(v > 0 for g in by.values() for v in g.values())}
    return {"rules": rules, "comparisons": res, "main_effect_by": by, "rise_in_good_days_rejected": {k: float(v.mean()) for k, v in rej.items()},
            "by_kind": {n: dict(zip(KINDS, map(float, v.mean(0)))) for n, v in y.items()}}


def main():
    from study3_run import Log, calls
    log = Log(ROOT / "checks/study3/replies.jsonl")
    if not all(log.settled(c[0]) for c in calls()): sys.exit("Not all replies are in. Nothing is scored before that.")
    scores, base = {}, {}
    for dataset in TABLES:
        mine = [i for i, _, d in drafts() if d == dataset]
        r = score_dataset(dataset, {f"{i}/{a}": log.suite(f"{i}/{a}") for i in mine for a in ("draft", *ARMS)})
        for i in mine: scores[i] = {a: r[f"{i}/{a}"] for a in ("draft", *ARMS)}
        base[dataset] = {s: r[s] for s in ("simple", "stat_k3")}
    out = analyse(scores)
    (ROOT / "results/study3.json").write_text(json.dumps({**out, "baselines": base, "scores": scores}, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
