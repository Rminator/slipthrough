# Comparison with automatic check-writing tools

**Locked by the commit that adds this file.** That commit and the tools' checks (`checks/tools/`) are on GitHub before any of these checks is
scored on a later or damaged day. Afterwards nothing here or in the code changes; a needed fix gets its own commit and is reported.

## Question
Are Claude's first drafts any better than checks written automatically from the same month of clean data?

## What was already seen
Study 3 is finished, so Claude's scores are known: its first drafts caught 57% of damage and rejected 4% of good days on average. This comparison
was added afterwards and is reported as an addition, not as part of study 3's locked plan. The author chose an automatic tool after no independent
data engineer was available. The tools were run on January's data and their checks were read; none was scored.

## The tools
| Name | What it is |
|---|---|
| `history` (main) | Auto-Validate-by-History (Tu et al., KDD 2023), false alarm budget 0.1% per column, the paper's example |
| `history_loose` | The same with a budget of 1% |
| `deequ` | Amazon's Deequ 3.0.3, every suggestion rule it offers, default settings |

- `history` is our own implementation (`history_checks.py`), because the authors' code is not public. The file lists where it differs from the paper.
  It is the main comparison because it learns from day-to-day variation and picks checks by testing them on synthetic errors, so we expect it to be the
  strongest. Some of the paper's own synthetic errors resemble ours, such as wrong units and missing values. That favours the tool.
- `deequ` is a widely used library. Its suggestions are translated to SQL (`deequ_checks.py`). Many are exact values for the whole month, which no
  single day meets, so they drop out in the January step below.
  Where Deequ treats missing values differently in the code it prints and in the check it attaches, the printed code is used; the other form
  would fail on every January day.
- The tools read all of January's rows. Claude saw one page of summary figures and 15 rows. That also favours the tools.

## Scoring
- Same data, later days, damaged days, levels and code as study 3. As for Claude, checks that fail on any January day are removed first.
- **Damage caught:** the tool minus Claude's 18 first drafts, averaged within each dataset, then over the three datasets.
- **Good days rejected:** the same difference, reported next to it. The two are never merged into one score.
- 95% bootstrap interval (5000 resamples, seed 2031) over Claude's drafts and the kinds of damage.
- `python compare_tools.py score` runs once.

## Rules for the wording
1. If the interval for damage caught excludes zero, and the side that caught more did not reject over 5 points more good days, that side did better on
   this test.
2. If the interval excludes zero but that side rejected over 5 points more good days, it is a trade-off and no winner is named.
3. Otherwise there was no clear difference. That does not mean the two are equal.

The headline uses `history`. All three are reported, by dataset and by kind of damage, whichever way it goes.

## Limits
- A tool is not a person. The paper still has no baseline written by a data engineer.
- The method behind `history` is meant to be refitted as new days arrive. Here every set of checks, Claude's included, is fixed after January.
- An AI assistant implemented `history` and wrote this plan, knowing the kinds of damage and Claude's results.
