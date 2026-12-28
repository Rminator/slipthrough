# Study 3: does feedback carry over to errors it did not describe?

**Status: approved by Nitin Gaonkar on 27 December 2026 (US Pacific time) and locked by the tag `prereg-study3`**, before any model was run
on these datasets. After the tag nothing here or in the code changes; a needed fix gets its own commit and tag, and is reported.

## What was already seen
Experiments 1 and 2 (taxi data, Claude Opus 5.6). In experiment 2 feedback gained 29 points over a plain retry on shown damage and 6 on
damage not shown, but those were different kinds of damage. Most of the 6 came from one kind. While building this study, only the two
rule-based baselines were scored on the new datasets. No model was run on them. A usage trial asked each model for checks on the old taxi
prompt; those replies are not scored.

## Design
- **Models:** `claude-opus-5-6`, `claude-sonnet-5-6`, `claude-haiku-5-5`, through Claude Code on a Claude plan, effort `medium`, at most 32,000
  output tokens. Each call is a new session with no tools, files, memory or settings. Claude Code adds about 200 words of its own.
- **Datasets:** Bitcoin transactions (a fixed quarter), NOAA daily weather (stations that measure temperature), US airline on-time records.
  One batch is one day. Check writers see January 2026. The 90 days of February, March and July 2026 are the later days.
  `study3.py` holds a fingerprint of each dataset, and the run refuses to start if the data differ.
- **Drafts:** 2 per model and dataset, 18 in all. Each is revised five times by separate calls: `plain`, `feedback_A`, `feedback_B`,
  `describe_A`, `describe_B`. That is 108 calls. Prompts are built by `study3.py`.
- **Damage:** 12 kinds (`slipthrough/tables.py`) at 0.1, 0.3, 1, 3, 10 and 30% of a day's rows. For each draft a fixed random split puts 6 in
  half A and 6 in half B. Feedback gives the draft's catch rates on 8 January days for one half. Describe lists the same kinds without results.
- **Scoring:** as in experiments 1 and 2. Checks that fail on any January day are removed. A kind's score is the share of 15 damaged later days
  caught by a check that passed on the undamaged day, averaged over the six levels.

## Collection
- One full repeat finishes before the next. Nothing is scored until all replies are in.
- A reply that is not a valid list of checks, is refused, cut off or took more than one turn is asked again, up to 3 replies in total. If none is
  valid, that set counts as having no checks. Technical errors are not replies; after 4 on one call the run pauses.
- Plan limits only pause the run. If paid usage credits cover a call, the run stops. The Claude Code version may not change.

## Rules
Comparisons use the same draft and the same kinds of damage. Intervals are 95% percentile bootstrap, 5000 resamples, seed 2030, resampling
drafts and kinds of damage.

1. **Main claim** (feedback, shown minus held back): supported if the mean is at least 10 points and the interval is above zero.
2. **Carry-over** (feedback, held back minus plain): supported if the mean is at least 5 points and the interval is above zero; small if the whole
   interval is below 10 points; otherwise inconclusive. If both hold, it is reported as supported.
3. **No hidden cost:** the mean rise in later days rejected, feedback minus plain, is at most 5 points.
4. **Holds everywhere:** the main effect is above zero for each model and each dataset. If not, the paper says where it fails.

Secondary, no pass mark: the same comparisons for `describe`; feedback minus describe on shown kinds; results by kind of damage; the `simple` and
`stat_k3` baselines. Everything is reported whichever way it goes.

## Limits
- Three models from one company, run through Claude Code. No claim about other AI models.
- The damage is artificial and an AI assistant chose the kinds. It also wrote this plan and the code.
- With 12 kinds the margin of error is about 11 points for rule 1 and 8 for rule 2, so a carry-over near 5 points may stay inconclusive.
- Later days are assumed good. Some hold real disruption, such as storms or a rise in Bitcoin volume, so "rejected" is not always wrong.
