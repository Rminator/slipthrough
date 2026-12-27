"""Feedback experiment. `prompts`: write the revision prompts. `score`: compare the revised suites."""
import json, statistics as st, sys
from collections import defaultdict
from pathlib import Path
import duckdb
from run import LEVELS, ROOT
from slipthrough import DAMAGE, UNSEEN, evaluate, failed_by_suite, load_suite

OUT = ROOT / "checks/feedback"
TEXT = {
    "missing_chunk": "a continuous stretch of the day's trips, ordered by pickup time, is missing",
    "wrong_unit": "trip_distance is in kilometres instead of miles for some trips",
    "stale": "some trips are replaced by trips from the same weekday one week earlier, with their old dates",
    "shifted": "fare_amount is 20% too high for some trips, total_amount unchanged",
}

def connect():
    con = duckdb.connect(str(ROOT / "data/trips.duckdb"), read_only=True)
    con.execute("set enable_external_access = false")
    days = [r[0] for r in con.execute("select distinct batch_date from trips order by 1").fetchall()]
    return con, [d for d in days if (d.year, d.month) == (2024, 1)], [d for d in days if (d.year, d.month) != (2024, 1)]

def rates(rows, kinds, n):
    r = defaultdict(int)
    for x in rows:
        r[x["suite"], x["damage"], x["level"]] += x["caught"]
    return lambda s, k, l: r[s, k, l] / n

def prompts():
    con, ref, _ = connect()
    drafts = {f"run{i}": load_suite(ROOT / f"checks/ai/run{i}.json") for i in range(1, 6)}
    days = ref[7::3]  # stale damage needs data from a week earlier
    good, caught = evaluate(con, drafts, ref, days, LEVELS)
    rate = rates(caught, DAMAGE, len(days))
    task = (ROOT / "checks/ai/PROMPT.md").read_text()
    for s, suite in drafts.items():
        base = task + "\n## Your earlier checks\n\nYou wrote these checks for this task:\n\n```json\n" + json.dumps(suite, indent=1) + "\n```\n"
        ask = "\n## Your task now\n\nReview and improve your checks. {}Real batches can have many kinds of problems. Reply with the complete new JSON list in the same format. It replaces the old one, so include every check you want to keep.\n"
        table = "\n".join(f"| {TEXT[k]} | " + " | ".join(f"{rate(s, k, l):.0%}" for l in LEVELS) + " |" for k in DAMAGE)
        rejected = sum(x["rejected"] for x in good if x["suite"] == s)
        report = (f"\n## Test report on your earlier checks\n\nYour checks were run on January days, undamaged and damaged on purpose. "
                  f"They rejected {rejected} of {len(ref)} undamaged January days.\n\nShare of damaged days your checks rejected, by share of the day's trips damaged:\n\n"
                  "| damage | " + " | ".join(f"{l:.1%}" for l in LEVELS) + " |\n|---" + "|---" * len(LEVELS) + "|\n" + table + "\n")
        (OUT / "prompts").mkdir(parents=True, exist_ok=True)
        (OUT / f"prompts/retry_{s}.md").write_text(base + ask.format(""))
        (OUT / f"prompts/feedback_{s}.md").write_text(base + report + ask.format("Use the test report. "))
        if s == "run1": print(report)

def score():
    con, ref, good_days = connect()
    have = set(ref + good_days)
    usable = [d for d in good_days if (d - (ref[1] - ref[0]) * 7) in have]
    dmg = [usable[i * (len(usable) - 1) // 14] for i in range(15)]
    raw = {f"draft_run{i}": load_suite(ROOT / f"checks/ai/run{i}.json") for i in range(1, 6)}
    raw |= {f"{a}_run{i}": load_suite(OUT / f"{a}_run{i}.json") for a in ("retry", "feedback") for i in range(1, 6)}
    bad = defaultdict(set)
    for d in ref:
        con.execute("create or replace temp table batch as select * from trips where batch_date = ?", [d])
        for s, f in failed_by_suite(con, raw).items(): bad[s] |= f
    suites = {s: [c for c in v if c["name"] not in bad[s]] for s, v in raw.items()}
    good, caught = evaluate(con, suites, good_days, dmg, LEVELS, workers=6, kinds=UNSEEN + DAMAGE)
    rate = rates(caught, UNSEEN + DAMAGE, len(dmg))
    res = {s: {"checks": len(suites[s]), "removed_on_january": sorted(bad[s]),
               "rejected": sum(x["rejected"] for x in good if x["suite"] == s) / len(good_days),
               "unseen": st.mean(rate(s, k, l) for k in UNSEEN for l in LEVELS), "shown": st.mean(rate(s, k, l) for k in DAMAGE for l in LEVELS),
               "rates": {k: [rate(s, k, l) for l in LEVELS] for k in UNSEEN + DAMAGE}} for s in suites}
    pair = lambda m: [res[f"feedback_run{i}"][m] - res[f"retry_run{i}"][m] for i in range(1, 6)]
    u, r = pair("unseen"), pair("rejected")
    rule = {"unseen_differences": u, "rejected_differences": r, "median_unseen_at_least_10": st.median(u) >= 0.10 - 1e-9,
            "higher_in_4_of_5": sum(x > 0 for x in u) >= 4, "median_rejected_at_most_5": st.median(r) <= 0.05 + 1e-9}
    rule["continue"] = rule["median_unseen_at_least_10"] and rule["higher_in_4_of_5"] and rule["median_rejected_at_most_5"]
    fails = {"good": defaultdict(int), "caught": defaultdict(int)}
    for x in good:
        for f in x["failed"]: fails["good"][f"{x['suite']}: {f}"] += 1
    for x in caught:
        for f in x["failed"]: fails["caught"][f"{x['suite']} / {x['damage']}: {f}"] += 1
    (ROOT / "results/feedback.json").write_text(json.dumps({"levels": LEVELS, "suites": res, "rule": rule, "failed_checks": fails}, indent=1))
    print("suite | checks (removed) | later days rejected | unseen caught | shown caught")
    for s, x in res.items(): print(f"{s} | {x['checks']} ({len(x['removed_on_january'])}) | {x['rejected']:.0%} | {x['unseen']:.1%} | {x['shown']:.1%}")
    for a in ("draft", "retry", "feedback"):
        print(a, {k: [round(st.median(res[f'{a}_run{i}']['rates'][k][j] for i in range(1, 6)), 2) for j in range(len(LEVELS))] for k in UNSEEN + DAMAGE})
    print(json.dumps(rule, indent=1))

if __name__ == "__main__":
    {"prompts": prompts, "score": score}[sys.argv[1]]()
