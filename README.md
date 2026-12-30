# slipthrough

**When you tell an AI which data errors its checks missed, does it also get better at catching the ones you didn't mention?**

Hardly. We asked three Claude models to write data quality checks for Bitcoin transactions, daily weather reports and US flights, then damaged the data in 12 ways to see what got past.

![Damage caught when each kind was described and when it was held back](figures/study3.png)

- **Naming an error helps.** Checks caught 10.8 points more of a kind of damage when it had been described than when it had been held back (95% interval 4.3 to 18.4). That narrowly passed the mark of 10 points set in advance.
- **The help barely spreads.** On damage that was held back, feedback beat a plain "review and improve" by 1.5 points (−1.1 to 4.0), which may be zero.
- **Claude beat two automatic tools.** Its first drafts caught 57% of the damage and rejected 4% of good days. The better tool caught 23% and rejected 27%. This comparison was added after the main results were known.

**Read the paper: [PAPER_STUDY3.md](PAPER_STUDY3.md)**

> **Please note**
> - This is a white paper. It is **not peer reviewed**.
> - An AI assistant (Claude), directed by the author, designed the study, wrote the code, ran the scoring and drafted the paper. The models tested are also Claude models.
> - The damage is artificial, only Claude models were tested, and no human engineer's checks were compared.

## How it was done

The rules, prompts and code were locked with the tag [`prereg-study3`](../../tree/prereg-study3) before any model was asked. All replies were committed before scoring, and scoring ran once. The commit history shows the order.

| Path | Contents |
|---|---|
| [PAPER_STUDY3.md](PAPER_STUDY3.md) | The paper |
| [DESIGN_STUDY3.md](DESIGN_STUDY3.md) | The locked plan and pass marks |
| [DESIGN_TOOLS.md](DESIGN_TOOLS.md) | The rules for the comparison with automatic tools |
| `checks/study3/`, `checks/tools/` | Every reply from the models, and the tools' checks |
| `results/study3.json`, `results/tools.json` | All scores |
| `study3*.py`, `compare_tools.py` | Prompts, collection and scoring |
| `history_checks.py`, `deequ_checks.py` | The two automatic tools |
| `slipthrough/` | The code that damages data and runs checks |

## Repeat the results

You need Python 3.10 or later and about 4 GB of disk. This uses the saved replies and does not contact any AI model.

```bash
python -m venv .venv && .venv/bin/pip install -e '.[test,plot,study3]'
.venv/bin/pytest
.venv/bin/python prepare_study3.py   # downloads about 2.5 GB of public data
.venv/bin/python study3_score.py     # about 15 minutes on four cores
.venv/bin/python plot_study3.py
```

To repeat the tool comparison, delete `results/tools.json` and run `compare_tools.py score`. It takes about 3 minutes.

## The pilot

Two small experiments on New York taxi data came first, and led to the study above. Both ended in "stop" under their own rules. They are written up in [PAPER.md](PAPER.md), with their methods in [DESIGN.md](DESIGN.md) and [DESIGN_FEEDBACK.md](DESIGN_FEEDBACK.md).

```bash
.venv/bin/python prepare.py          # downloads about 210 MB of taxi data
.venv/bin/python run.py              # experiment 1
.venv/bin/python feedback.py score   # experiment 2
```

To try your own checks on the taxi data, save a JSON list like this as `checks/ai/<name>.json` and run `run.py`. Each `sql` is one DuckDB expression over one day, the table `batch`, that is true when the data is fine. The result appears as `ai_<name>` in `results/summary.md`.

```json
[{"name": "enough_trips", "sql": "count(*) > 40000"}]
```

## License and data

Code: [Apache-2.0](LICENSE). The full datasets are public and are downloaded by the scripts. This repository includes only these parts of them:

- **Weather:** `snapshots/weather_2026.parquet` is a filtered and reshaped copy of NOAA's [Global Historical Climatology Network Daily](https://registry.opendata.aws/noaa-ghcn/) (CC0), accessed in December 2026. It covers four months and only stations that report temperature, so it is **not the original NOAA data**. It is saved here because NOAA revises its files. NOAA does not endorse this work.
- **Bitcoin:** small samples and summary figures in the prompts, checks and results, from the [AWS Public Blockchain Data](https://registry.opendata.aws/aws-public-blockchain/).
- **Flights:** the same, from the US Bureau of Transportation Statistics, [Reporting Carrier On-Time Performance](https://www.transtats.bts.gov/).
- **Taxi trips:** the same, for January 2024, from the [NYC Taxi and Limousine Commission](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page).
