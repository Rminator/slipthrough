"""Draw figures/feedback.png from results/feedback.json. Needs matplotlib."""
import json, statistics as st
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).parent
S = json.loads((ROOT / "results/feedback.json").read_text())["suites"]
ROWS = [("draft", "First draft"), ("retry", "Plain “review and improve”"), ("feedback", "With a report of misses")]
INK, SOFT, GRID, BLUE = "#191919", "#666666", "#e4e4e4", "#257de0"
plt.rcParams.update({"font.family": ["Helvetica Neue", "Arial", "DejaVu Sans"], "font.size": 11, "text.color": INK})
fig, axes = plt.subplots(1, 2, figsize=(9.2, 3.5), sharex=True, sharey=True, facecolor="white")
for ax, key, title in zip(axes, ("shown", "unseen"), ("Damage it was shown", "Damage it was not shown")):
    for y, (a, _) in enumerate(ROWS):
        v = [100 * S[f"{a}_run{i}"][key] for i in range(1, 6)]
        m = st.median(v)
        ax.plot([m, m], [y - .27, y + .27], color=INK, lw=2, solid_capstyle="round", zorder=2)
        ax.scatter(v, [y + d for d in (-.12, -.06, 0, .06, .12)], s=75, color=BLUE, edgecolor="white", linewidth=1.5, zorder=3)
        ax.text(m, y - .33, f"{m:.1f}%", ha="center", va="bottom", fontweight="bold")
    ax.set_title(title, loc="left", fontsize=12, fontweight="bold", pad=10)
    ax.set(xlim=(0, 80), ylim=(2.5, -.75), xticks=range(0, 81, 20), yticks=range(3))
    ax.set_xticklabels([f"{x}%" for x in range(0, 81, 20)], color=SOFT)
    ax.set_yticklabels([n for _, n in ROWS], color=INK)
    ax.grid(axis="x", color=GRID, lw=.8); ax.set_axisbelow(True); ax.tick_params(length=0)
    for s in ax.spines.values(): s.set_visible(False)
fig.text(.01, .02, "Damaged days caught, averaged over damage types and levels. Dot: one of five check sets. Line: median.", color=SOFT, fontsize=9.5)
fig.tight_layout(rect=(0, .07, 1, 1), w_pad=2.5)
(ROOT / "figures").mkdir(exist_ok=True)
fig.savefig(ROOT / "figures/feedback.png", dpi=180)
