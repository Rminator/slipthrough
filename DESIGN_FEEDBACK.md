# Feedback experiment (written 2026-12-27, before any revised checks or unseen-damage results existed)

**Question.** If an AI is shown which errors its data checks missed, do its revised checks also catch kinds
of errors it was not shown, without rejecting more good data?

**Drafts.** The five AI suites from the pilot (`checks/ai/run1..5.json`).

**Two revisions of each draft**, each by a fresh subagent that sees the original prompt and the draft:
- `retry`: asked to review and improve the checks.
- `feedback`: the same request, plus a report of how often the draft caught each *shown* damage at each
  level. The report uses January days only, so nothing about later months leaks.

**Shown damage**: `missing_chunk`, `wrong_unit`, `stale`, `shifted` (as in the pilot).

**Unseen damage**, same levels (0.1 to 30% of a day's trips), never mentioned to the subagents:
- `duplicated`: trips appear twice.
- `swapped_zones`: pickup and dropoff zones are exchanged.
- `zero_tip`: tip_amount is 0, total_amount unchanged. Trips that had a tip only.
- `late_dropoff`: dropoff time is one hour too late.
- `recoded_payment`: card payments (1) are labelled cash (2).

For the last three kinds only some trips can be damaged; the level is still a share of all the day's trips.

**Scoring.** Same 91 later days and 15 damaged days as the pilot. Checks failing on any January day are
removed first. Catch rate = average over unseen damage types and levels. Compared in pairs (same draft).

**Decision rule.** Continue only if all three hold:
1. the median paired difference, `feedback` minus `retry`, in unseen catch rate is at least 10 points;
2. `feedback` is higher in at least 4 of the 5 pairs;
3. the median paired difference in later days rejected is at most 5 points.

Otherwise stop. Results on shown damage are reported but do not count: improving there is expected.

**Known limits.** Five pairs, one dataset, one AI model. The person choosing the unseen types (an AI
assistant) had seen the drafts' pilot results and some of their checks, but no results on these types.

## Outcome, 2026-12-27: STOP under the decision rule

| rule | result | met |
|---|---|---|
| unseen catch rate, `feedback` minus `retry`, median at least 10 points | +5.8 points | no |
| higher in at least 4 of 5 pairs | 4 of 5 | yes |
| later days rejected, median difference at most 5 points | 0 points (two suites: +5 and +10) | yes |

On *shown* damage the median paired gain over `retry` was about 29 points. The contrast between 29 and 6 was not a
registered test. It is an observation that would need a new, separately registered study.

Checks run: the tool logs show each of the 10 subagents (claude-opus-5-6) read only its own prompt and wrote only its answer.
