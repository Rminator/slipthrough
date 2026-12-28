"""Draw figures/study3.png from results/study3.json. Needs matplotlib."""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from slipthrough.tables import KINDS
from study3 import halves

ROOT = Path(__file__).parent
S = json.loads((ROOT / "results/study3.json").read_text())["scores"]
NAMES = {"missing_block": "Block of rows missing", "missing_category": "One group's rows missing", "duplicated": "Rows duplicated", "stale": "Last week's rows sent again",
         "wrong_unit": "Wrong unit", "too_high": "Values 20% too high", "zeroed": "Values set to zero", "rounded": "Values rounded",
         "swapped": "Two columns swapped", "shifted_time": "Times an hour late", "recoded": "One code relabelled", "blanked": "Values blanked out"}
INK, SOFT, GRID, BLUE, GRAY = "#191919", "#666666", "#e4e4e4", "#257de0", "#8a8a8a"


def mean(kind, shown):
    half = lambda d: "A" if (kind in halves(d)["A"]) == shown else "B"
    return 100 * np.mean([S[d][f"feedback_{half(d)}"]["caught"][kind] for d in S])


rows = sorted(((mean(k, True) - mean(k, False), k) for k in KINDS), reverse=True)
plt.rcParams.update({"font.family": ["Helvetica Neue", "Arial", "DejaVu Sans"], "font.size": 11, "text.color": INK})
fig, ax = plt.subplots(figsize=(9.2, 5.4), facecolor="white")
for y, (gap, k) in enumerate(rows):
    a, b = mean(k, False), mean(k, True)
    ax.plot([a, b], [y, y], color=BLUE, lw=2, alpha=.45, zorder=2)
    ax.scatter(a, y, s=80, facecolor="white", edgecolor=GRAY, linewidth=2, zorder=3, label="Held back" if y == 0 else None)
    ax.scatter(b, y, s=80, color=BLUE, edgecolor="white", linewidth=1.5, zorder=4, label="Described, with test results" if y == 0 else None)
    ax.text(106, y, f"{gap:+.0f}" if abs(gap) >= .5 else "0", ha="center", va="center", fontweight="bold")
ax.text(106, -.95, "Gain, points", ha="center", va="center", color=SOFT, fontsize=9.5)
ax.set(xlim=(0, 112), ylim=(len(rows) - .4, -.7), xticks=range(0, 101, 20), yticks=range(len(rows)))
ax.set_xticklabels([f"{x}%" for x in range(0, 101, 20)], color=SOFT)
ax.set_yticklabels([NAMES[k] for _, k in rows], color=INK)
ax.grid(axis="x", color=GRID, lw=.8); ax.set_axisbelow(True); ax.tick_params(length=0)
for s in ax.spines.values(): s.set_visible(False)
ax.legend(loc="lower left", bbox_to_anchor=(-.01, 1.03), ncol=2, frameon=False, handletextpad=.3, columnspacing=1.5)
fig.text(.01, .015, "Damaged days caught, averaged over six damage levels and 18 first drafts. Each kind of damage was described in one\nrevision of a draft and held back in another.", color=SOFT, fontsize=9.5)
fig.tight_layout(rect=(0, .07, 1, 1))
fig.savefig(ROOT / "figures/study3.png", dpi=180)
