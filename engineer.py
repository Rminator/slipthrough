"""Compare checks written by data engineers with Claude's first drafts. Rules: DESIGN_ENGINEER.md.

    python engineer.py pack      # build engineer_pack.zip, to send to each engineer
    python engineer.py score     # once, when all checks are in checks/engineer/E1/, E2/ ...
"""
import argparse, csv, io, json, re, sys, zipfile
from pathlib import Path
import numpy as np
from slipthrough.tables import KINDS, TABLES
from study3 import ROOT, ROWS, connect, draft_prompt
from study3_score import score_dataset

BOOT, SEED = 5000, 2031
HERE = ROOT / "checks/engineer"
MARK = "-- check:"
README = """# Data checks: what we'd like you to do

Thank you for helping. We are comparing data quality checks written by experienced data engineers with checks written by an AI model.
Both get exactly the same information. It takes up to 45 minutes for each of three datasets, and you can do them on different days.

1. Open `bitcoin/TASK.md`. It describes the data and what a check looks like.
2. Write your checks in `bitcoin/checks.sql`. The example there shows the format.
3. If you like, test that they run: `pip install duckdb==2.0.1`, then `python check.py`. It only tells you whether each check runs, not whether it is a good one.
4. Do the same for `weather` and `flights`, in any order.
5. Fill in `ABOUT_YOU.txt` and send the folder back.

**Please**
- Work alone and do not use AI tools, including code completion. DuckDB's documentation is fine.
- Use only what is in this folder. Please do not download the data or look up this project.
- Stop after 45 minutes per dataset, even if you are not finished.
- Do not discuss it with anyone else taking part.

**What happens with your checks:** they are run on later days of real data, some of it damaged on purpose. Your checks and results may be published
with the study. Your name will not be, unless you ask for it. Taking part is voluntary and you can stop at any time.
"""
ABOUT = """Years working with data:
Have you written data checks at work (yes/no):
Minutes spent on bitcoin:
Minutes spent on weather:
Minutes spent on flights:
Did you use any AI tool (yes/no):
Had you seen this study or its results before (yes/no):
Anything we should know:
"""
CHECK = '''"""Does each check run? Needs: pip install duckdb==2.0.1. Usage: python check.py"""
import csv, re
from pathlib import Path
import duckdb

MARK = "-- check:"


def read_checks(text):
    """[(name, sql)] from a checks.sql file. Lines that are only a comment are dropped."""
    out = []
    for part in ("\\n" + text).split("\\n" + MARK)[1:]:
        name, _, body = part.partition("\\n")
        sql = "\\n".join(x for x in body.splitlines() if not x.strip().startswith("--")).strip().rstrip(";").strip()
        out.append((name.strip(), sql))
    return out


def problems(con, checks):
    """{name: what is wrong}"""
    bad, seen = {}, set()
    for name, sql in checks:
        if not name or name in seen: bad[name or "(no name)"] = "every check needs its own name"
        seen.add(name)
        if re.search(r"\\bselect\\b", sql, re.I):
            bad[name] = "please write one expression, without select"
            continue
        try:
            kind = con.execute(f"select typeof(({sql}\\n)) from batch").fetchall()
            if len(kind) != 1: bad[name] = "must give one answer for the whole batch, so use count, avg, min and so on"
            elif kind[0][0] != "BOOLEAN": bad[name] = f"must be true or false, but gives {kind[0][0]}"
        except duckdb.Error as e:
            bad[name] = str(e).splitlines()[0]
    return bad


def sample_table(folder):
    con = duckdb.connect()
    rows = list(csv.reader(open(folder / "sample.csv", newline="", encoding="utf-8")))
    con.execute("create table batch (" + ", ".join(f"{n} {t}" for n, t in zip(rows[0], rows[1])) + ")")
    con.executemany(f"insert into batch values ({', '.join('?' * len(rows[0]))})", [[x or None for x in r] for r in rows[2:]])
    return con


if __name__ == "__main__":
    for d in ("bitcoin", "weather", "flights"):
        folder = Path(__file__).parent / d
        checks = read_checks((folder / "checks.sql").read_text(encoding="utf-8"))
        bad = problems(sample_table(folder), checks)
        print(f"{d}: {len(checks) - len(bad)} of {len(checks)} checks run")
        for name, why in bad.items(): print(f"  {name}: {why}")
'''


def task(con, dataset):
    """Claude's first-draft prompt, with only the reply format changed."""
    text = draft_prompt(con, dataset)
    lines = text.split("\n")
    at = next(i for i, x in enumerate(lines) if x.startswith("Reply with only a JSON list"))
    example = re.search(r'for example "(.*?)"\. It is run', lines[at]).group(1)
    lines[at] = (f"Write your checks in `checks.sql`. Each check is a line `{MARK} its_name` followed by one DuckDB aggregate expression over the table `batch` that is "
                 f"true when the data is fine, for example `{example}`. It is run as `select (<your expression>) from batch`. No subqueries, no other tables. Names must be unique.")
    return "\n".join(lines), example


def pack(path):
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        put = lambda name, text: z.writestr(f"data_checks/{name}", text)
        put("README.md", README); put("ABOUT_YOU.txt", ABOUT); put("check.py", CHECK)
        for d in TABLES:
            con, _, _ = connect(d)
            text, example = task(con, d)
            put(f"{d}/TASK.md", text)
            put(f"{d}/checks.sql", f"-- {ROWS[d]}: write your checks below. Keep, change or delete this example.\n\n{MARK} example_no_missing_values\n{example}\n")
            cols = [(n, t) for n, t, *_ in con.execute("describe select * exclude (rid) from rows").fetchall()]
            rows = con.execute("select * exclude (rid) from rows where month(batch_date) = 1 order by hash(rid, 3), rid limit 15").fetchall()
            out = io.StringIO(); csv.writer(out).writerows([[n for n, _ in cols], [t for _, t in cols], *rows])
            put(f"{d}/sample.csv", out.getvalue())
            con.close()


def read_suite(path):
    ns = {"__name__": "check"}
    exec(CHECK, ns)  # the same reader the engineer tested with
    return [{"name": n, "sql": s + "\n"} for n, s in ns["read_checks"](path.read_text(encoding="utf-8"))]


def compare(eng, claude):
    """eng, claude: {dataset: [score]}. Differences are engineers minus Claude, each dataset counting the same."""
    grid = lambda s: np.array([[np.mean(x["caught"][k]) for k in KINDS] for x in s])
    E, C = {d: grid(eng[d]) for d in eng}, {d: grid(claude[d]) for d in eng}
    rng, boot = np.random.default_rng(SEED), []
    for _ in range(BOOT):
        kinds = rng.integers(0, len(KINDS), len(KINDS))
        boot.append(np.mean([E[d][:, kinds].mean() - C[d][rng.integers(0, len(C[d]), len(C[d]))][:, kinds].mean() for d in E]))
    lo, hi = np.percentile(boot, [2.5, 97.5])
    rejected = float(np.mean([np.mean([x["rejected"] for x in eng[d]]) - np.mean([x["rejected"] for x in claude[d]]) for d in E]))
    caught = float(np.mean([E[d].mean() - C[d].mean() for d in E]))
    if lo <= 0 <= hi: verdict = "no clear difference"
    elif (rejected if lo > 0 else -rejected) > 0.05: verdict = "trade-off"
    else: verdict = "engineers did better" if lo > 0 else "Claude did better"
    return {"caught": caught, "interval": [float(lo), float(hi)], "good_days_rejected": rejected, "verdict": verdict}


def score():
    people = sorted(p.name for p in HERE.glob("E*") if p.is_dir())
    missing = [f"{p}/{d}" for p in people for d in TABLES if not (HERE / p / d / "checks.sql").exists()]
    if not people or missing: sys.exit(f"Checks are missing: {missing or 'no engineers yet'}. Nothing was scored.")
    if (ROOT / "results/engineer.json").exists(): sys.exit("results/engineer.json exists. This is scored once.")
    old = json.loads((ROOT / "results/study3.json").read_text())["scores"]
    eng = {}
    for d in TABLES:
        r = score_dataset(d, {p: read_suite(HERE / p / d / "checks.sql") for p in people})
        eng[d] = {p: r[p] for p in people}
    claude = {d: [v["draft"] for i, v in old.items() if i.split("-")[1] == d] for d in TABLES}
    out = {**compare({d: list(v.values()) for d, v in eng.items()}, claude), "engineers": len(people), "scores": eng}
    (ROOT / "results/engineer.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k != "scores"}, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("action", choices=["pack", "score"])
    if ap.parse_args().action == "pack":
        pack(ROOT / "engineer_pack.zip"); print("Wrote engineer_pack.zip")
    else:
        score()
