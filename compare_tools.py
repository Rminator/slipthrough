"""Compare automatic check-writing tools with Claude's first drafts. Rules: DESIGN_TOOLS.md.

    python compare_tools.py write    # the two `history` sets, from January alone; `deequ` comes from deequ_checks.py
    python compare_tools.py score    # once
"""
import argparse, json, sys
import numpy as np
from history_checks import write
from slipthrough.tables import KINDS, TABLES
from study3 import ROOT, connect
from study3_score import score_dataset

BUDGET = {"history": 0.001, "history_loose": 0.01}
TOOLS = (*BUDGET, "deequ")
BOOT, SEED = 5000, 2031
path = lambda dataset, tool: ROOT / f"checks/tools/{dataset}_{tool}.json"


def compare(tool, claude):
    """tool: {dataset: score}, claude: {dataset: [score per draft]}. Differences are the tool minus Claude, each dataset counting the same."""
    grid = lambda s: np.array([[np.mean(x["caught"][k]) for k in KINDS] for x in s])
    T, C = {d: grid([tool[d]])[0] for d in tool}, {d: grid(claude[d]) for d in tool}
    rng, boot = np.random.default_rng(SEED), []
    for _ in range(BOOT):
        kinds = rng.integers(0, len(KINDS), len(KINDS))
        boot.append(np.mean([T[d][kinds].mean() - C[d][rng.integers(0, len(C[d]), len(C[d]))][:, kinds].mean() for d in T]))
    lo, hi = map(float, np.percentile(boot, [2.5, 97.5]))
    rejected = float(np.mean([tool[d]["rejected"] - np.mean([x["rejected"] for x in claude[d]]) for d in T]))
    if lo <= 0 <= hi: verdict = "no clear difference"
    elif (rejected if lo > 0 else -rejected) > 0.05: verdict = "trade-off"
    else: verdict = "tool did better" if lo > 0 else "Claude did better"
    return {"caught": float(np.mean([T[d].mean() - C[d].mean() for d in T])), "interval": [lo, hi], "good_days_rejected": rejected, "verdict": verdict,
            "by_dataset": {d: {"tool": float(T[d].mean()), "claude": float(C[d].mean())} for d in T}}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("action", choices=["write", "score"])
    if ap.parse_args().action == "write":
        for d in TABLES:
            con, jan, _ = connect(d)
            for tool, budget in BUDGET.items():
                path(d, tool).parent.mkdir(parents=True, exist_ok=True)
                path(d, tool).write_text(json.dumps(write(con, jan, budget), indent=1) + "\n")
            con.close()
        return
    out = ROOT / "results/tools.json"
    if out.exists(): sys.exit("results/tools.json exists. This is scored once.")
    old = json.loads((ROOT / "results/study3.json").read_text())["scores"]
    claude = {d: [v["draft"] for i, v in old.items() if i.split("-")[1] == d] for d in TABLES}
    scores = {d: score_dataset(d, {t: json.loads(path(d, t).read_text()) for t in TOOLS}) for d in TABLES}
    res = {t: compare({d: scores[d][t] for d in TABLES}, claude) for t in TOOLS}
    out.write_text(json.dumps({"comparisons": res, "scores": {d: {t: scores[d][t] for t in TOOLS} for d in TABLES}}, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
