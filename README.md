# slipthrough

**How much damaged data gets past your data checks, and how often do they reject good data?**

slipthrough damages a day of data by a known amount, runs your checks, and reports the smallest damage they catch.

![Damage caught by first drafts, plain revisions and revisions with feedback](figures/feedback.png)

We used it to test AI-written checks on New York taxi data. Showing an AI what its checks missed helped a lot on those errors, and much less on kinds it was not shown. Read the [white paper](PAPER.md).

A larger follow-up tests three Claude models on Bitcoin, weather and flight data, with rules fixed in advance. Read [the follow-up paper](PAPER_STUDY3.md).

> **Status: research code.** The damage functions are written for the taxi data's columns. To use another dataset, adapt `damage()` in `slipthrough/core.py`. Both experiments ended in "stop" under their pre-written rules.

## Run it

```bash
python -m venv .venv && .venv/bin/pip install -e '.[test,plot]'
.venv/bin/pytest
.venv/bin/python prepare.py         # downloads about 210 MB of taxi data, uses about 830 MB of disk
.venv/bin/python run.py             # experiment 1, about 1.5 minutes on an 8-core laptop
.venv/bin/python feedback.py score  # experiment 2, about 8 minutes
.venv/bin/python plot.py
```

## Test your own checks on the taxi data

Write a JSON list of `{"name": ..., "sql": ...}`. Each `sql` is one DuckDB expression over the table `batch` that is true when the data is fine:

```json
[{"name": "enough_trips", "sql": "count(*) > 40000"}]
```

Save it as `checks/ai/<name>.json` and run `run.py`. It appears as `ai_<name>` in `results/summary.md`. Checks run read-only with file and network access turned off.

## What is here

| Path | Contents |
|---|---|
| [PAPER.md](PAPER.md) | The white paper |
| [DESIGN.md](DESIGN.md), [DESIGN_FEEDBACK.md](DESIGN_FEEDBACK.md) | Methods and stop rules, written before the results they judge, with outcomes added |
| `slipthrough/` | Damage, scoring |
| `checks/` | Prompts and every set of checks |
| `results/` | All results |

## License

Code: [Apache-2.0](LICENSE). Taxi data: NYC Taxi and Limousine Commission, downloaded from its public site and not included, apart from a small January 2024 sample and summary in the prompts.
