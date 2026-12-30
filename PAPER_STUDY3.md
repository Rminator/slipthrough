# Claude writes better data checks for the errors you name, and hardly better ones for the rest

Nitin Gaonkar · 29 December 2026 · White paper, not peer reviewed

## Summary

Data teams increasingly ask AI models to write the checks that accept or reject new data. One natural way to improve those checks is to tell the model what they missed. We tested whether that also helps with kinds of error the model was *not* told about.

Three Claude models wrote and revised checks for three public datasets: Bitcoin transactions, daily weather reports and US flights. We then damaged the data in 12 ways. For every first draft, each kind of damage was described to the model in one revision and held back in another, so the two can be compared directly. The plan, code and pass marks were fixed before any model saw these datasets.

- **Naming an error helps.** Checks caught 10.8 points more of a kind of damage when it had been described than when it had been held back (95% interval 4.3 to 18.4). This narrowly passed the mark of 10 points we had set.
- **The help barely spreads.** On held-back damage, feedback beat a plain "review and improve" by 1.5 points (−1.1 to 4.0). By our rules that is small, and it may be zero.
- **A list may be enough.** A plain list of possible errors worked about as well as a full test report. The report added 1.0 point (−3.0 to 4.7).
- **Claude beat automatic tools.** In a comparison added later, Claude's first drafts caught 57% of the damage and rejected 4% of good days. The better of two automatic tools caught 23% and rejected 27%.

**In practice: tell the model which failures you fear, and do not assume it has covered the ones you left out.**

## 1. The question

A new batch of data arrives every day, and a set of checks decides whether to let it in. The checks can fail in two ways: they can accept damaged data, or reject good data. A fair test has to measure both.

AI models can write such checks in seconds. They can also revise them. If we plant errors in the data, see which ones slip past, and show the model the result, we expect better checks for *those* errors. But the failure that hurts is usually the one nobody thought to plant. So we asked:

> Does feedback about some kinds of error improve checks for other kinds?

The answer changes how much a good test score is worth. If feedback spreads, a high score on known errors suggests broad protection. If it does not, the score says little beyond the errors in the test.

## 2. Related work

We searched for related work but did not do a systematic review.

- **Automatic checks.** Deequ [1] suggests checks from a profile of the data. Auto-Validate-by-History [2] builds them from a pipeline's past runs, and tests them against injected errors and real later data.
- **AI-written checks.** Akella et al. [3] generate rules with language models and test them with 10, 20 and 30% of cells corrupted. LeDQeR [4] turns an undetected bad row into rules meant to catch the same type of error in future.
- **Feedback.** PrismaDV [5] tunes its prompts using the outcomes of past runs, then tests on new data and new tasks. As far as we could tell, it does not report results by error type. In software testing, MutGen [6] shows a model the planted bugs its tests missed.
- **Evaluation.** A recent survey [7] finds that few studies of generated rules compare against a baseline or measure false alarms on good data.

We did not find a study that measures whether feedback on some kinds of data error carries over to kinds left out of it.

## 3. The pilot

Two small experiments on New York taxi data, with Claude Opus 5.6, came first (`PAPER.md`). Both ended in "stop" under their own rules. In the second, feedback gained about 29 points on the damage it described and about 6 points on damage it did not.

That contrast was not planned, and it had a flaw. The two groups held *different* kinds of damage, so one group may simply have been harder to catch. The study below was designed to remove that flaw, with more models, more datasets and rules fixed in advance.

## 4. Method

### Data

One batch is one day. The check writers saw only January 2026. The 90 days of February, March and July 2026 served as later, good data.

| Dataset | Rows per day |
|---|---|
| Bitcoin transactions, a fixed random quarter [8] | 72,000 to 225,000 |
| Daily weather reports from stations that measure temperature, NOAA [9] | about 10,000 |
| US domestic flights, Bureau of Transportation Statistics [10] | 15,000 to 21,000 |

### Checks

A check is one SQL expression over a single day that is true when the data is fine. A day is rejected if any check in the set fails. Any check that failed on a January day was removed before scoring, because it was wrong about data its writer had been told was normal.

### Models and prompts

We used Claude Opus 5.6, Sonnet 5.6 and Haiku 5.5 through Claude Code, at medium effort. Every call was a new session with no tools, files or memory. The prompt held one page of facts about January: column ranges, daily averages and 15 sample rows. Claude Code adds about 200 words of its own.

### Design

Each model wrote two first drafts per dataset, 18 in all. For each draft, a fixed random split put the 12 kinds of damage into halves A and B. Separate calls then revised the draft in five ways, which makes 108 calls in total.

| Revision | What the model saw besides its draft |
|---|---|
| Plain | "Review and improve" |
| Report A, Report B | How often the draft caught each kind of damage in that half, on damaged January days |
| List A, List B | The kinds of damage in that half, with no results |

So for the same draft, every kind of damage is described once and held back once. Comparing the two cancels out how hard each kind is to catch. We call the reports *feedback*.

### Damage and scoring

The 12 kinds of damage cover missing, repeated and outdated rows, and wrong values such as a wrong unit or two swapped columns. Appendix A lists them. Each was applied to 0.1, 0.3, 1, 3, 10 and 30% of a day's rows, on 15 later days per dataset.

- **Damage caught** is the share of damaged days on which a check fails that had passed on the same day undamaged, averaged over the six levels.
- **Good days rejected** is the share of the 90 undamaged later days that the set rejects.

Differences are in percentage points. Intervals are 95% bootstrap intervals that resample both the drafts and the kinds of damage.

### Fixed in advance

The rules, prompts and code were locked with a tag on GitHub before the first call. All replies were saved there before scoring, and scoring ran once. Before the lock, only two simple rule-based baselines had been scored on these datasets.

## 5. Results

### The four rules

| Rule set in advance | Result | Outcome |
|---|---|---|
| **Main claim.** Described minus held back is at least 10 points, with the interval above zero | +10.8 (4.3 to 18.4) | Supported |
| **Carry-over.** Held back minus plain is at least 5 points, with the interval above zero. Called small if the whole interval is below 10 | +1.5 (−1.1 to 4.0) | Small |
| **No hidden cost.** Good days rejected rise by at most 5 points | +1.9 | Met |
| **Holds everywhere.** The main effect is above zero for each model and each dataset | +4.8 to +18.7 | Met |

Averaged over everything, first drafts caught 56.9% of the damage and plain revisions 58.2%. Revisions with a report caught 59.7% of the damage held back from them and 70.5% of the damage described to them.

This was not a matter of writing more checks. Plain revisions had the most, 47 per set on average, against 42 for revisions with a report.

### Where naming the error helped

![Damage caught when each kind was described and when it was held back](figures/study3.png)

The largest gains came from damage that leaves the data looking plausible: a relabelled code, two swapped columns, missing rows, rounding and shifted times. Two kinds left no room to improve. Every set caught repeated rows and last week's rows every time.

Rounding in the weather data shows what happens. When rounding was held back, none of the six sets caught it at any level. Three of the six did check the number of decimals:

```sql
count(*) filter (where abs(tmax * 10 - round(tmax * 10)) > 0.0001) = 0
```

That rejects 12.34 degrees but accepts 12, so rounded data passes. When rounding was described, all six sets caught it once enough rows were affected, five of them from 10% of rows or less. They had added a different kind of check, a limit on how many readings may be whole degrees:

```sql
count(*) filter (where tmax = round(tmax)) <= 0.2 * count(*)
```

The models could write this check all along. They did so only when told about the problem.

### By model and dataset

| | Gain from describing the damage |
|---|---|
| Haiku 5.5 | +8.5 |
| Opus 5.6 | +11.8 |
| Sonnet 5.6 | +12.2 |
| Bitcoin | +4.8 |
| Flights | +9.0 |
| Weather | +18.7 |

Each figure rests on only six drafts, so these are descriptive. The gain was smallest on Bitcoin, where first drafts already caught 73% of the damage, and largest on weather, where they caught 37%. The gain did not appear for every kind on every dataset. For flight times shifted by an hour, sets that were told about it did worse than sets that were not (Appendix B).

### A list against a report

A plain list of errors, with no test results, gave almost the same gap between described and held-back damage: 10.5 points (4.9 to 17.2). On described damage the report beat the list by 1.0 point (−3.0 to 4.7). This was a secondary comparison with no pass mark. It suggests the useful part of a test report is the name of the error, not the score.

## 6. Are Claude's checks any good to begin with?

The results so far compare Claude with itself. To see how its checks stand against an ordinary alternative, we compared its first drafts with checks that software writes from the same month of clean data.

This comparison was added after the results above were known. It had its own rules, and those rules and the tools' checks were on GitHub before scoring (`DESIGN_TOOLS.md`).

| Checks | Damage caught | Good days rejected | Claude minus tool, damage caught |
|---|---|---|---|
| **Claude's first drafts** | **57%** | **4%** | |
| History method [2], the main comparison | 23% | 27% | +34 (16 to 51) |
| History method, looser limits | 23% | 31% | +34 (16 to 51) |
| Deequ [1], every rule it offers | 13% | 19% | +44 (23 to 65) |

Claude caught more and rejected fewer good days than each tool, so by the rules it did better.

| Caught / good days rejected | Bitcoin | Weather | Flights |
|---|---|---|---|
| Claude's first drafts | 73% / 2% | 37% / 7% | 61% / 2% |
| History method | 20% / 4% | 34% / 41% | 15% / 36% |
| Deequ | 12% / 1% | 13% / 54% | 13% / 1% |

**Why Claude did better.** The tools judge one column at a time. Claude also compared columns, for example "inputs minus outputs equals the fee" for Bitcoin, or "the record's date is the batch's date". Checks like these can notice a single wrong row.

**Where it did not.** The history method caught more missing rows: 17% against 11% when a block was missing, and 17% against 5% when one group's rows were. Claude's drafts were poor at judging whether a day had enough rows.

**How fair this is.** The tools read every January row, while Claude saw one page. On the other hand, the history method is meant to be refitted as new days arrive. Here every set stayed fixed after January, so warmer weather, or a change in the number of airlines, counted against it. We wrote our own version of that method because we found no public code from its authors.

Two simpler baselines were scored with the main study. Checks for missing values, known codes and widened January ranges caught 8% and rejected 32% of good days. Limits of three standard deviations around January's daily figures caught 35% and rejected 75%. (That last set kept checks that failed in January, because such limits fail on some January days by design.)

## 7. How firm is the main result?

The direction is firm. The size is not. We made these checks after seeing the results.

- The gain was positive for all 18 drafts.
- Leaving out any one draft gives a gain of 9.9 to 11.4 points.
- Leaving out any one kind of damage gives 9.2 to 11.8 points. Without relabelled codes, swapped columns or missing blocks, it falls just below our mark of 10.
- Leaving out the two kinds that were always caught raises it to 13.0 points (5.8 to 21.1).

We also re-scored 14 randomly chosen results of the main study, and 24 of the tool comparison, with separately written scoring loops that used the same damage code. All matched.

## 8. What this means in practice

- **List the failures you fear.** It costs a few lines in a prompt, and here it worked about as well as building a test report.
- **Think about the list.** The model improved on what was on it and hardly at all on what was not. The list is where your knowledge of the data matters most.
- **Do not read a better score as better cover.** A set that improves on known errors may be no better on the others.
- **Hold some kinds of error back when you test.** If you score checks only on errors you described, you will overestimate how well they protect you.
- **Check the row counts yourself.** Missing rows were what Claude's drafts caught least often.

## 9. Limits

- We tested three models from one company, through Claude Code, on one task. We make no claim about other AI models.
- The damage is artificial. Real errors may be easier or harder to catch, and the averages depend on which kinds and levels were chosen.
- An AI assistant, directed by the author, chose the 12 kinds of damage, wrote the plan and code, ran the scoring and drafted this paper. It is a Claude model, like the models tested.
- With 12 kinds of damage the intervals are wide. A carry-over of up to about 4 points is still possible.
- A check could use only one expression over one day, with no access to earlier days. Checks used at work often compare with the past.
- Later days were assumed to be good. Some hold real disruption, such as storms, so a rejection is not always wrong.
- We compared Claude with software, not with people. There is no baseline written by data engineers.
- The tool comparison was planned after Claude's results were known, by the assistant that also wrote our version of the history method.

## 10. Conclusion

Telling Claude about an error made its checks better at catching that error, on every dataset and with every model we tried. It did little for errors we left out. The models were often able to write the missing check. What they seemed to lack was the hint that it was needed. For now, that hint has to come from someone who knows how the data can go wrong.

## Appendix A. The damage

What the models were told about each kind, when it was described to them.

| Kind | Bitcoin | Weather | Flights |
|---|---|---|---|
| Block of rows missing | a continuous stretch of the day's transactions, ordered by block\_timestamp, is missing | a continuous stretch of the day's reports, ordered by station\_id, is missing | a continuous stretch of the day's flights, ordered by sched\_dep\_time, is missing |
| One group's rows missing | some transactions with version 2 are missing | some reports with source '7' are missing | some flights of airlines WN and AA are missing |
| Rows duplicated | some transactions appear twice | some station reports appear twice | some flights appear twice |
| Last week's rows sent again | some transactions are replaced by transactions from one week earlier, with their old dates and times | some station reports are replaced by station reports from one week earlier, with their old dates and times | some flights are replaced by flights from one week earlier, with their old dates and times |
| Wrong unit | fee is in thousandths of a bitcoin instead of bitcoin | tmax is in Fahrenheit instead of Celsius | distance is in kilometres instead of miles |
| Values 20% too high | fee is 20% too high | tmax is 20% too high (further from zero) | air\_minutes is 20% too high |
| Values set to zero | fee is 0 instead of its real value | tmax is 0 instead of its real value | taxi\_out is 0 instead of its real value |
| Values rounded | output\_value is rounded to 2 decimals | tmax is rounded to whole degrees | arr\_delay is rounded to the nearest 10 minutes |
| Two columns swapped | input\_count and output\_count are swapped | tmax and tmin are swapped | taxi\_out and taxi\_in are swapped |
| Times an hour late | block\_timestamp is one hour too late | obs\_time is one hour too late | arr\_time is one hour too late |
| One code relabelled | version 2 is recorded as version 1 | source '7' is recorded as 'C' | flights that were not cancelled are recorded as cancelled |
| Values blanked out | virtual\_size is missing (null) | prcp is missing (null) | sched\_minutes is missing (null) |

## Appendix B. Damage caught by kind

Percent of damaged days caught, averaged over the six levels. *Held back* and *Report* are the two sides of the main comparison. The last three columns show held back → report for each dataset, with six drafts behind each figure.

| Kind | Plain | Held back | Report | List | Bitcoin | Weather | Flights |
|---|---|---|---|---|---|---|---|
| One code relabelled | 33 | 36 | 65 | 64 | 7 → 10 | 11 → 86 | 91 → 100 |
| Two columns swapped | 40 | 38 | 64 | 54 | 81 → 100 | 32 → 56 | 3 → 36 |
| Block of rows missing | 15 | 16 | 37 | 39 | 18 → 34 | 19 → 30 | 12 → 47 |
| One group's rows missing | 7 | 10 | 27 | 22 | 4 → 23 | 19 → 30 | 8 → 28 |
| Values rounded | 48 | 52 | 67 | 62 | 100 → 100 | 0 → 35 | 56 → 67 |
| Times an hour late | 53 | 50 | 61 | 66 | 100 → 100 | 15 → 56 | 37 → 28 |
| Values 20% too high | 65 | 68 | 72 | 72 | 100 → 100 | 6 → 17 | 99 → 100 |
| Values set to zero | 73 | 79 | 83 | 84 | 100 → 100 | 37 → 49 | 99 → 100 |
| Values blanked out | 69 | 72 | 74 | 75 | 100 → 100 | 18 → 22 | 99 → 100 |
| Wrong unit | 95 | 93 | 94 | 96 | 100 → 100 | 100 → 98 | 80 → 84 |
| Rows duplicated | 100 | 100 | 100 | 100 | 100 → 100 | 100 → 100 | 100 → 100 |
| Last week's rows sent again | 100 | 100 | 100 | 100 | 100 → 100 | 100 → 100 | 100 → 100 |

## Reproducing this

The code, prompts, replies and results are at [github.com/Rminator/slipthrough](https://github.com/Rminator/slipthrough).

- `DESIGN_STUDY3.md` is the locked plan (tag `prereg-study3`), and `checks/study3/replies.jsonl` holds every reply. One of the 109 replies was not valid and was asked again, as the plan allows.
- `python prepare_study3.py` rebuilds the data, and `python study3_score.py` recomputes the main results in about 15 minutes on four cores.
- `python compare_tools.py score` recomputes the tool comparison from the checks saved in `checks/tools`, once `results/tools.json` is removed.
- The AI step itself will not repeat exactly.

## References

1. Schelter et al. *Automating Large-Scale Data Quality Verification.* VLDB 2018. [PDF](https://www.vldb.org/pvldb/vol11/p1781-schelter.pdf). Software: [Deequ](https://github.com/awslabs/deequ), version 3.0.3.
2. Tu et al. *Auto-Validate by-History: Auto-Program Data Quality Constraints to Validate Recurring Data Pipelines.* KDD 2023. [arXiv:2306.02421](https://arxiv.org/abs/2306.02421)
3. Akella, Kaul, Narayanam, Mehta. *Quality Assessment of Tabular Data using Large Language Models and Code Generation.* 2025. [arXiv:2509.10572](https://arxiv.org/abs/2509.10572)
4. Glock et al. *Data Quality Rule Generation with LLMs.* 2026. [arXiv:2609.06053](https://arxiv.org/abs/2609.06053)
5. Chen, Phani, Schelter. *PrismaDV: Automated Task-Aware Data Unit Test Generation.* 2026. [arXiv:2604.21765](https://arxiv.org/abs/2604.21765)
6. Wang, Xu, Briand, Liu. *Mutation-Guided Unit Test Generation with a Large Language Model.* 2025. [arXiv:2506.02954](https://arxiv.org/abs/2506.02954)
7. Gargouri, Reza, Elderini. *What Does a Passing Data-Quality Test Establish? A Critical Survey of Validation Oracles in Data Pipelines.* 2026. [arXiv:2612.23535](https://arxiv.org/abs/2612.23535)
8. [AWS Public Blockchain Data](https://registry.opendata.aws/aws-public-blockchain/)
9. NOAA. [Global Historical Climatology Network Daily](https://registry.opendata.aws/noaa-ghcn/)
10. US Bureau of Transportation Statistics. [Reporting Carrier On-Time Performance](https://www.transtats.bts.gov/)
