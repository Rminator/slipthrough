# AI-written data checks: feedback fixes what you show, and less of what you don't

Nitin Gaonkar · Draft, 27 December 2026 · Not peer reviewed

## Summary

Data teams increasingly ask AI models to write the checks that accept or reject new data. We ran two small experiments on public New York taxi data to see how much damaged data gets past such checks, and whether telling the AI what it missed helps.

- **First drafts were safe but blunt.** Five AI-written sets of checks rejected none of 91 later days of normal data. They caught old data that had been sent again, but reliably noticed a missing block of trips only when 30% of the day was gone. They never caught distances recorded in kilometres instead of miles.
- **Feedback worked well on the errors it described.** After seeing a report of what they missed, the revised checks caught 68.1% of that damage on average, against 39.4% after a plain request to "review and improve".
- **It helped much less on other errors.** On five kinds of damage the AI was not told about, the figures were 50.0% and 44.4%. The median gain over the plain request was 5.8 points, below the 10 points we had set in advance as worth pursuing.

Both experiments ended in "stop" under rules written before the results they judged. We report them because the pattern is useful: **an AI can write good checks for the failures you describe, but that does not mean it has covered the ones you did not.**

## 1. The question

A data check can fail in two ways. It can accept damaged data, or reject good data. Loose limits cause the first and tight limits cause the second, so a fair test has to measure both.

Many checks, such as "no missing IDs", fail on a single bad row. Harder cases are errors that leave every row looking normal: part of a day missing, a changed unit, a fee that is slightly wrong. For these, *how much* damage it takes to trigger a check matters.

We asked:

1. Do AI-written checks catch damaged data without rejecting good new data, compared with simple and statistical checks?
2. If an AI is shown the errors its checks missed, do its revised checks also catch kinds of errors it was not shown?

## 2. Related work

We searched for related work but did not do a systematic review.

- **Automatic checks.** Auto-Validate-by-History [1] builds checks from a pipeline's past runs and tests them against varying amounts of injected errors and real later data.
- **AI-written checks.** Akella et al. [2] generate rules with language models and test them with 10, 20 and 30% of cells corrupted. LeDQeR [3] turns an undetected bad row into rules meant to catch the same type of error in future.
- **Feedback.** PrismaDV [4] writes checks from the code that uses the data and tunes its prompts using the outcomes of past runs, then tests on new data and new tasks. Its authors suggest automated error injection as a next step. In software testing, MutGen [5] shows a model the planted bugs its tests missed.
- **Evaluation.** A recent survey [6] calls for tests on held-out data that report detection and false rejection together, and leaves open whether generated rules add to a well-built manual suite.

We did not find a study that measures whether feedback on some kinds of data error carries over to kinds left out of the feedback.

## 3. Method

**Data.** Yellow taxi trips published by the New York City Taxi and Limousine Commission [7]. One batch is one day, about 100,000 trips. Check writers saw only a profile of January 2024. The 91 days of February, March and July 2024 served as good new data.

**Checks.** Each check is one SQL expression that is true when a batch is fine. A set of checks rejects a batch if any check fails.

**Damage.** We damaged 0.1, 0.3, 1, 3, 10 or 30% of a day's trips, on 15 days spread over the later months.

| Shown to the AI in experiment 2 | Not shown |
|---|---|
| A continuous block of trips is missing | Trips are duplicated |
| Distance is in km instead of miles | Pickup and dropoff zones are swapped |
| Trips are replaced by last week's | Tip is set to zero, total unchanged |
| Fare is 20% too high, total unchanged | Dropoff is one hour late |
| | Card payments are labelled as cash |

**Measures.** *Days rejected* is the share of the 91 later days a set rejects. *Damage caught* is the share of damaged days on which a check fails that had passed on the same day undamaged, averaged over damage types and levels. *Caught reliably* means on at least 80% of days, at that level and every higher one.

**AI model.** Claude Opus 5.6, run as separate subagents in a coding assistant. Logs confirm that each one read only its own prompt and wrote only its answer. In experiment 2, each of the five first drafts was revised twice, by separate subagents: once with a plain request, and once with the same request plus a report of its misses on damaged January days. Neither prompt mentioned the "not shown" damage.

**Rules set in advance.** Each experiment had a written continue-or-stop rule (`DESIGN.md`, `DESIGN_FEEDBACK.md`). The first was tightened once, after the baseline results but before any AI checks existed: we removed "last week's trips" from the score, because one obvious date check catches it. These files were not registered with an outside service, and they were first committed together with the results, so the repository history cannot confirm the order.

## 4. Experiment 1: first drafts

| Checks | Good later days rejected | Damage caught* |
|---|---|---|
| Simple (missing values, valid codes, wide ranges) | 0% | 0% |
| AI-written, median of 5 sets | 0% | 11.9% |
| Statistical, January mean ± 3 standard deviations | 62.6% | 8.9% |

*Leaves out last week's trips. The AI sets caught those reliably from 0.1 or 0.3% of trips; the other two did not.*

The rule required a 20-point difference from *both* baselines on either measure. The AI checks matched the simple ones on days rejected and beat them by 11.9 points on damage caught, so the outcome was **stop**.

Rejections by the statistical checks were often reactions to real change. Trips with missing passenger data rose from 4.7% in January to 11.9% in March, and all 31 July days were rejected. "Rejected" therefore does not always mean "wrong to reject".

## 5. Experiment 2: feedback

![Damage caught by first drafts, plain revisions and revisions with feedback](figures/feedback.png)

| Median of 5 sets | Shown damage caught | Not-shown damage caught | Good later days rejected |
|---|---|---|---|
| First draft | 32.5% | 34.9% | 0% |
| Plain "review and improve" | 39.4% | 44.4% | 0% |
| With a report of misses | 68.1% | 50.0% | 0% |

*Shown damage here includes last week's trips.*

| Rule for continuing (feedback compared with plain request, same draft) | Result | Met |
|---|---|---|
| Median gain on not-shown damage of at least 10 points | 5.8 points | No |
| Higher in at least 4 of 5 pairs | 4 of 5 | Yes |
| Median rise in days rejected of at most 5 points | 0 points | Yes |

The outcome was **stop**. Two of the five feedback sets did reject some good days, 5.5% and 9.9%.

**Where feedback helped.** The smallest damage each set caught reliably, for shown types:

| Damage | First drafts | Plain request | With feedback |
|---|---|---|---|
| Missing block | 30% | 10–30% | 0.3–1% |
| Km instead of miles | never | never | 10% |
| Fare 20% too high | 10%, 30%, 30%, never, never | 10–30% | 1–3% |

The new checks were specific. Some looked for gaps in pickup times. Others compared the fare with the least a trip of that distance should cost.

**Where it did not.** Swapped zones were caught reliably only at 30% of trips, by all five plain sets and four of the five feedback sets. Late dropoffs were caught by two of the five plain sets, from 10% of trips, and by none of the feedback sets.

**Partial carry-over.** Feedback did improve on zero tips, from mostly 10% of trips to 3%. This is probably because the checks that compare the parts of a bill with its total, prompted by the wrong-fare report, also notice a missing tip.

The median gain from feedback over the plain request was 28.6 points on shown damage and 5.8 on not-shown damage. We did not set out to test that contrast, so treat it as an observation, not a confirmed finding.

## 6. What this means in practice

- **Test your checks with planted errors.** Our simple checks looked sensible and caught none of the damage.
- **Tell the AI which failures matter to you.** Specific feedback produced much better checks for them.
- **Keep some error types back.** If you score checks only on the errors you described, you will overestimate how well they protect you.
- **Always ask for a second pass.** Even a plain request improved every set on both kinds of damage without rejecting more good days.

## 7. Limits

- One dataset, one table, one AI model and five sets of checks. We make no claim about other settings and report no significance tests.
- The damage is artificial. Averages depend on which damage types and levels were chosen.
- An AI coding assistant, directed by the author, designed and ran the experiments, wrote the code and drafted this paper. It chose the not-shown damage after seeing the first drafts' earlier results, though before any results on that damage. It also wrote the simple checks knowing the shown damage types. There is no human-written baseline.
- The subagents were not clean model calls. Their background context named another data quality project, but not the damage types.
- Days are not independent, and later days were assumed to be good.

## 8. Next step

The useful follow-up is a study designed to test the contrast itself: several datasets and models, checks written by data engineers, damage types chosen by someone who has not seen the checks, and a plan registered in advance.

## Reproducing this

Code, prompts, all 15 AI-written sets, results and design notes are in this repository. `python feedback.py score` recomputes experiment 2, and `python run.py` experiment 1. The AI step itself will not repeat exactly.

## References

1. Tu et al. *Auto-Validate by-History: Auto-Program Data Quality Constraints to Validate Recurring Data Pipelines.* KDD 2023. [arXiv:2306.02421](https://arxiv.org/abs/2306.02421)
2. Akella et al. *Quality Assessment of Tabular Data using Large Language Models and Code Generation.* 2025. [arXiv:2509.10572](https://arxiv.org/abs/2509.10572)
3. Glock et al. *Data Quality Rule Generation with LLMs.* 2026. [arXiv:2609.06053](https://arxiv.org/abs/2609.06053)
4. Chen et al. *PrismaDV: Automated Task-Aware Data Unit Test Generation.* 2026. [arXiv:2604.21765](https://arxiv.org/abs/2604.21765)
5. Wang et al. *Mutation-Guided Unit Test Generation with a Large Language Model.* [arXiv:2506.02954](https://arxiv.org/abs/2506.02954)
6. Gargouri, Reza, Elderini. *What Does a Passing Data-Quality Test Establish? A Critical Survey of Validation Oracles in Data Pipelines.* 2026. [arXiv:2612.23535](https://arxiv.org/abs/2612.23535)
7. New York City Taxi and Limousine Commission. [Trip Record Data](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page)
