# Claude writes better data checks for the errors you name, and hardly better ones for the rest

Nitin Gaonkar · Draft, 28 December 2026 · Not peer reviewed

## Summary

Data teams increasingly ask AI models to write the checks that accept or reject new data. A natural way to improve those checks is to tell the model what they missed. We tested whether that also helps with kinds of error the model was *not* told about.

Three Claude models wrote and revised checks for three public datasets: Bitcoin transactions, daily weather reports and US flights. We damaged the data in 12 ways. Each kind of damage was described to the model in one revision and held back in another, so the two can be compared directly. The plan, code and pass marks were locked in a private repository before any model saw these datasets.

- **Naming an error helps.** Checks caught 10.8 points more of a kind of damage when it had been described than when it had been held back (95% interval 4.3 to 18.4). This passed our mark of 10 points, narrowly.
- **The help barely spreads.** On held-back damage, feedback beat a plain "review and improve" by 1.5 points (−1.1 to 4.0). Under our rules that counts as small, and it may be zero.
- **A list may be enough.** Listing possible errors did about as well as a full report of test results. The report added 1.0 point (−3.0 to 4.7).
- **Claude beat automatic tools.** In a comparison added later, its first drafts caught 57% of damage and rejected 4% of good days. The better of two automatic tools caught 23% and rejected 27%.

**In practice: tell the model which failures you fear, and do not assume it has covered the ones you left out.**

## 1. The question

A data check can fail in two ways: it can accept damaged data, or reject good data. A fair test measures both.

If a model is shown the errors its checks missed, better results on *those* errors are expected. What matters in practice is the error nobody thought of. So we asked: **does feedback about some kinds of error improve checks for other kinds?**

## 2. Related work

We searched for related work but did not do a systematic review.

- **Automatic checks.** Auto-Validate-by-History [1] builds checks from a pipeline's past runs and tests them against injected errors and real later data.
- **AI-written checks.** Akella et al. [2] generate rules with language models and test them with 10, 20 and 30% of cells corrupted. LeDQeR [3] turns an undetected bad row into rules meant to catch the same type of error in future.
- **Feedback.** PrismaDV [4] tunes its prompts using the outcomes of past runs, then tests on new data and new tasks. Its held-back batches may include error types absent from the learning batches, but the paper does not report results by error type. In software testing, MutGen [5] shows a model the planted bugs its tests missed.
- **Evaluation.** A recent survey [6] calls for tests on held-out data that report detection and false rejection together.

We did not find a study that measures whether feedback on some kinds of data error carries over to kinds left out of it.

## 3. What led to this study

Two small experiments on New York taxi data, with Claude Opus 5.6, came first (`PAPER.md`). Both ended in "stop" under their own rules. In the second, feedback gained about 29 points on the damage it described and about 6 on damage it did not.

That contrast was not planned, and it had a flaw: the two groups held *different* kinds of damage, so one group may simply have been harder to catch. This study removes that flaw.

## 4. Method

**Data.** One batch is one day. The models saw only a profile of January 2026: column ranges, daily averages and 15 sample rows. The 90 days of February, March and July 2026 served as good new data.

| Dataset | Rows per day |
|---|---|
| Bitcoin transactions, a fixed random quarter [7] | 72,000 to 225,000 |
| Daily weather reports from stations that measure temperature, NOAA [8] | about 10,000 |
| US domestic flights, Bureau of Transportation Statistics [9] | 15,000 to 21,000 |

**Checks.** Each check is one SQL expression that is true when a batch is fine. A set rejects a batch if any check fails. Checks that failed on any January day were removed before scoring.

**Models.** Claude Opus 5.6, Sonnet 5.6 and Haiku 5.5, run through Claude Code at medium effort. Every call was a new session with no tools, files or memory. Claude Code adds about 200 words of its own to each prompt.

**Design.** Each model wrote two first drafts per dataset, 18 in all. A fixed random split put the 12 kinds of damage into halves A and B, differently for each draft. Separate calls then revised each draft five ways:

| Revision | What the model saw besides its draft |
|---|---|
| Plain | "Review and improve" |
| Feedback A, Feedback B | How often the draft caught each kind of damage in that half, on damaged January days |
| Description A, Description B | A list of the kinds of damage in that half, with no results |

So every kind of damage is described once and held back once for the same draft. Comparing those two removes differences in how hard each kind is to catch.

**Damage.** The 12 kinds are listed in the figure below. Each was applied to 0.1, 0.3, 1, 3, 10 and 30% of a day's rows, on 15 days per dataset. *Damage caught* is the share of damaged days on which a check fails that had passed on the same day undamaged, averaged over the six levels.

**Plan set in advance.** The rules and code were locked with a tag on GitHub before the first study call. The replies were saved there before scoring, and scoring ran once. Before the lock we had scored only two rule-based baselines on these datasets. Intervals are 95% bootstrap intervals that resample both drafts and kinds of damage.

## 5. Results

| Rule set in advance | Result | Outcome |
|---|---|---|
| **Main claim.** Described minus held back is at least 10 points, interval above zero | +10.8 (4.3 to 18.4) | Supported |
| **Carry-over.** Held back minus plain is at least 5 points, interval above zero; "small" if the interval is below 10 | +1.5 (−1.1 to 4.0) | Small |
| **No hidden cost.** Rise in good days rejected is at most 5 points | +1.9 | Met |
| **Holds everywhere.** Effect above zero for each model and dataset | 4.8 to 18.7 | Met |

![Damage caught when each kind was described and when it was held back](figures/study3.png)

**Where naming the error helped.** The largest gains came from damage that leaves the remaining values looking plausible: a relabelled code, two swapped columns, missing rows, rounding and shifted times.

**Where it could not help.** Duplicated rows and last week's rows were always caught, by every set. Wrong units were caught more than 90% of the time either way.

**By model and dataset.** The effect was similar across models: 8.5 points for Haiku, 11.8 for Opus and 12.2 for Sonnet. It varied more by dataset: 4.8 for Bitcoin, 9.0 for flights and 18.7 for weather. Only six drafts stand behind each figure, so these are descriptive.

**A list against a report (secondary, no pass mark).** With a plain list, the gap between described and held-back damage was 10.5 points (4.9 to 17.2), almost the same as with test results.

**A second pass alone did little.** Plain revisions caught 58.2% of damage on average, against 56.9% for first drafts.

### Against automatic tools

We added this comparison after the results above were known, with its own rules and the tools' checks on GitHub before scoring (`DESIGN_TOOLS.md`). It asks whether Claude's first drafts beat checks that software writes from the same month of clean data. Averages over the three datasets:

| Checks | Damage caught | Good days rejected | Claude minus tool, caught |
|---|---|---|---|
| **Claude's first drafts** | **57%** | **4%** | |
| History method [1], main comparison | 23% | 27% | 34 points (16 to 51) |
| History method, looser limits | 23% | 31% | 34 points (16 to 51) |
| Deequ [10], a widely used library | 13% | 19% | 44 points (23 to 65) |

By the rules set in advance, Claude did better than each tool: it caught more and rejected fewer good days.

**Why.** The tools judge one column at a time. Claude also wrote checks that compare columns, such as "inputs minus outputs equals the fee" for Bitcoin, or "the record's date is the batch's date". Those notice a single wrong row.

**Where the tools did as well or better.** On weather the history method caught 34% against Claude's 37%, though it rejected 41% of good days against 7%. Over all datasets it caught more missing rows than Claude: 17% against 11% for a missing block, and 17% against 5% for one group's rows. Counting rows against past days is something Claude's drafts did poorly.

**How fair this is.** The tools read every January row, while Claude saw one page. Against that, the history method is meant to be refitted as new days arrive, and here every set was fixed after January, so seasonal change counts against it. We wrote our own version of it because the authors' code is not public.

Two simpler sets were scored with the main study. Missing-value, known-code and range checks caught 8% and rejected 32%. Limits of three standard deviations around January's daily figures caught 35% but rejected 75%, partly because Bitcoin block numbers rise every day.

## 6. How firm is this?

The direction is firm and the size is not. These checks were made after seeing the results.

- The gap was positive for all 18 drafts.
- Leaving out any one draft gives a gap of 9.9 to 11.4 points.
- Leaving out one kind of damage gives 9.2 to 11.8. Without relabelled codes, swapped columns or a missing block, the gap falls just below our mark of 10.
- Leaving out the two kinds that were always caught raises it to 13.0 (5.8 to 21.1).

We also re-scored 14 randomly chosen results with separately written code. All 14 matched.

## 7. What this means in practice

- **List the failures you fear.** It is cheap, and it worked about as well here as building a test report.
- **Do not read better scores as better cover.** Checks improved on what was described and hardly at all elsewhere.
- **Keep some kinds of error back when you test.** Scoring only on the errors you described will overstate how well you are protected.

## 8. Limits

- Three models from one company, run through Claude Code. We make no claim about other AI models.
- The damage is artificial. An AI assistant chose the 12 kinds, wrote the plan and code, ran the scoring and drafted this paper, directed by the author. The models tested come from the same family.
- With 12 kinds of damage the intervals are wide. A carry-over of up to about 4 points is still possible.
- The model could describe a check in only one expression over one day, with no access to earlier days.
- Later days were assumed to be good. Some hold real disruption, so a rejection is not always wrong.
- There is no baseline written by data engineers. We compared Claude with software, not with people.
- The comparison with tools was planned after Claude's results were known, by the same AI assistant that built one of the tools.

## Reproducing this

`DESIGN_STUDY3.md` holds the locked plan (tag `prereg-study3`) and `checks/study3/replies.jsonl` every reply. One of the 109 replies was not valid and was asked again, as the plan allows. `python prepare_study3.py` rebuilds the data and `python study3_score.py` the results, in about 15 minutes on four cores. `python compare_tools.py score` compares the tools, from the checks saved in `checks/tools`. The AI step itself will not repeat exactly.

## References

1. Tu et al. *Auto-Validate by-History: Auto-Program Data Quality Constraints to Validate Recurring Data Pipelines.* KDD 2023. [arXiv:2306.02421](https://arxiv.org/abs/2306.02421)
2. Akella et al. *Quality Assessment of Tabular Data using Large Language Models and Code Generation.* 2025. [arXiv:2509.10572](https://arxiv.org/abs/2509.10572)
3. Glock et al. *Data Quality Rule Generation with LLMs.* 2026. [arXiv:2609.06053](https://arxiv.org/abs/2609.06053)
4. Chen et al. *PrismaDV: Automated Task-Aware Data Unit Test Generation.* 2026. [arXiv:2604.21765](https://arxiv.org/abs/2604.21765)
5. Wang et al. *Mutation-Guided Unit Test Generation with a Large Language Model.* [arXiv:2506.02954](https://arxiv.org/abs/2506.02954)
6. Gargouri, Reza, Elderini. *What Does a Passing Data-Quality Test Establish? A Critical Survey of Validation Oracles in Data Pipelines.* 2026. [arXiv:2612.23535](https://arxiv.org/abs/2612.23535)
7. [AWS Public Blockchain Data](https://registry.opendata.aws/aws-public-blockchain/)
8. NOAA. [Global Historical Climatology Network Daily](https://registry.opendata.aws/noaa-ghcn/)
9. US Bureau of Transportation Statistics. [Reporting Carrier On-Time Performance](https://www.transtats.bts.gov/)
10. Schelter et al. *Automating Large-Scale Data Quality Verification.* VLDB 2018. [PDF](https://www.vldb.org/pvldb/vol11/p1781-schelter.pdf). Software: [Deequ](https://github.com/awslabs/deequ)
