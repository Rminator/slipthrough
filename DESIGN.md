# Pilot design (written before any results existed)

**Question.** Can AI-written data checks catch damaged data without rejecting good new data?

**Data.** NYC TLC yellow taxi trips. One batch = one pickup day. January 2024 (31 days) is all that
check writers may see. Later days in February, March and July 2024 are the "good new data".
Trips whose pickup date is outside the file's month are dropped when batches are made.

**Check format.** Each check is one SQL aggregate expression over a table `batch`, true when the data
is fine. NULL or an error counts as a failed check. A suite rejects a batch if any check fails.

**Suites**
- `simple`: generic checks (nulls, allowed codes, wide ranges, not empty).
- `stat_kN`: for a fixed list of metrics, January mean +/- N standard deviations, N = 2, 3, 4, 6.
  A simple relative of Auto-Validate-by-History (arXiv 2306.02421), not a reimplementation.
- `ai_*`: written by an AI model from `checks/ai/PROMPT.md`. The prompt does not mention the damage types.

Checks that fail on any January day are removed from `simple` and `ai_*` first, as a careful user would
do. The number removed is reported.

**Damage**, at 0.1, 0.3, 1, 3, 10 and 30% of a day's trips
- `missing_chunk`: a contiguous run of trips, ordered by pickup time, is lost.
- `wrong_unit`: trip distance is in km instead of miles.
- `stale`: trips are replaced by trips from the same weekday one week earlier, keeping their old dates.
- `shifted`: fare_amount is 20% too high (total_amount unchanged).

**Measures**
- False alarm: share of undamaged later days rejected.
- Catch: a check that passed on the undamaged day fails on the damaged one. 15 evenly spaced later days.
- Smallest reliable catch: lowest level where at least 80% of days are caught, there and at all higher levels.

**Decision rule**
- Continue if the AI suite differs from both `simple` and `stat_k3` by at least 20 percentage points, in
  false alarms or in catch rate averaged over all damage types and levels.
- Stop if it is within 20 points of either one on both measures.

**Known limits.** One dataset, one table, artificial damage. `simple` was written by an AI assistant that
knew the damage types, so it is not a human baseline. Later days are assumed good and need review
before a rejection is called a false alarm. Days are not independent of each other.

## Amendment 1, 2026-12-27 (after the baseline run, before any AI-written checks existed)

- `stale` rows keep their old dates, so one check that pickup date equals `batch_date` catches them at any
  level. `simple` has no such check. That alone would move the average catch rate by up to 25 points and
  could trigger "continue". The catch rate used in the decision rule therefore leaves out `stale`,
  which is reported separately.
- At least 5 independently generated AI suites are used, and the median suite is compared.
- Many rejections by the statistical suites are real changes in the data (see README), so "false alarm"
  is read as "rejected a later day", not "was wrong to reject it".

## Outcome, 2026-12-27: STOP under the decision rule

Median of 5 AI suites, leaving out `stale` as amended:

| compared with | difference in later days rejected | difference in average catch rate |
|---|---|---|
| `simple` | 0 points | +11.9 points |
| `stat_k3` | -62.6 points | +3.0 points |

The rule needed 20 points or more against both. The AI suites are within 20 points of `simple` on both measures.

Deviation: the suites were written by five subagents (claude-opus-5-6) in a coding session, not by clean model
calls. Each read only its copy of the prompt and wrote its answer, which was checked in the tool logs. Their
background context named another data-quality project, but not this pilot's damage types.
