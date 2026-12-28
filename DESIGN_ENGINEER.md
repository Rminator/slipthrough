# Comparison with checks written by data engineers

**Status: draft, on hold until Nitin Gaonkar chooses who or what writes the checks.** Once approved, this file and `engineer.py` do not change, and they are on GitHub before
any engineer's checks come back. A needed fix gets its own commit and is reported.

## Question
Given the same information, how do checks written by a data engineer compare with Claude's first drafts?

## What was already seen
Study 3 is finished, so Claude's scores are known: its first drafts caught 57% of damage and rejected 4% of good days on average. No engineer's
checks exist yet. This comparison was added after study 3 and is reported as an addition, not as part of its locked plan.

## Who can take part
- Has written SQL data checks at work. Any number of people; three or more is much better than one.
- Has not seen this repository, the paper, the kinds of damage or any results. **That rules out the author.**
- Works alone, without AI tools. DuckDB's documentation is fine.

## What they do
- Each engineer gets `engineer_pack.zip`, built by `python engineer.py pack`. For each of the three datasets it holds the same facts, in the same
  words, as Claude's prompt for a first draft. They write one set of checks per dataset, up to 45 minutes each.
- `check.py` in the pack says whether each check runs. It uses only the 15 sample rows from the prompt and does not say whether a check passes.
  Claude had no such help. This favours the engineer.
- They note their years of experience and minutes spent. In the repository they are E1, E2 and so on; names are not stored.
- Checks that do not run are sent back once, with only the error message.

## Scoring
- Nothing is scored until the author says that no more engineers will take part. Then `python engineer.py score` runs once, on everything received.
- Data, damaged days, damage levels and removal of checks that fail in January are the same as in study 3, using its locked code.
- **Damage caught:** engineers minus Claude's 18 first drafts, averaged within each dataset, then over the three datasets.
- **Good days rejected:** the same difference, reported next to it. The two are never merged into one score.
- The interval is a 95% bootstrap (5000 resamples, seed 2031) over Claude's drafts and the kinds of damage. It does **not** cover differences
  between engineers.

## Rules for the wording
1. If the interval for damage caught excludes zero, and the side that caught more did not reject over 5 points more good days, the paper says that side did
   better on this test.
2. If the interval excludes zero but that side rejected over 5 points more good days, the paper reports a trade-off and names no winner.
3. Otherwise the paper says there was no clear difference. It does not say the two are equal.
4. With fewer than three engineers the paper speaks of "one engineer" or "two engineers", never of engineers in general.

Every engineer's result is reported, by dataset and by kind of damage, whichever way it goes.

## Limits
- A few people cannot stand for a profession. They work on unfamiliar data, from a page of facts, against a clock.
- At work an engineer could look at the data, ask its owners and see earlier days. This tests the same narrow task Claude had, not the job.
- An AI assistant wrote this plan and the code.
