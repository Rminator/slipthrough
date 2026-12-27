"""Run every suite on good and damaged days; write results/."""
import csv, json, time
from collections import defaultdict
from pathlib import Path
import duckdb
from slipthrough import DAMAGE, evaluate, failed_checks, load_suite, smallest_reliable

ROOT = Path(__file__).parent
LEVELS = [0.001, 0.003, 0.01, 0.03, 0.1, 0.3]
NUM = ["passenger_count", "trip_distance", "fare_amount", "extra", "mta_tax", "tip_amount", "tolls_amount",
       "improvement_surcharge", "total_amount", "congestion_surcharge", "Airport_fee"]
CODES = ["VendorID", "RatecodeID", "payment_type", "PULocationID", "DOLocationID"]

def metrics():
    m = {"rows": "count(*)", "minutes": "avg(least(date_diff('second', tpep_pickup_datetime, tpep_dropoff_datetime), 14400)) / 60"}
    for c in NUM:
        m |= {f"mean_{c}": f"avg({c})", f"median_{c}": f"median({c})", f"nulls_{c}": f"avg(({c} is null)::int)", f"negative_{c}": f"avg(({c} < 0)::int)"}
    for c in CODES:
        m |= {f"distinct_{c}": f"count(distinct {c})", f"nulls_{c}": f"avg(({c} is null)::int)"}
    return m

def stat_suite(con, days, k):
    m = metrics()
    rows = con.execute(f"select {', '.join(m.values())} from trips where batch_date in (select unnest(?::date[])) group by batch_date", [days]).fetchall()
    out = []
    for (name, sql), v in zip(m.items(), zip(*rows)):
        mu = sum(v) / len(v); sd = (sum((x - mu) ** 2 for x in v) / (len(v) - 1)) ** 0.5
        pad = k * sd + 1e-9 * max(1, abs(mu))
        out.append({"name": name, "sql": f"{sql} between {mu - pad!r} and {mu + pad!r}"})
    return out

def main():
    t = time.time()
    con = duckdb.connect(str(ROOT / "data/trips.duckdb"), read_only=True)
    con.execute("set enable_external_access = false")  # model-written SQL cannot reach files or the network
    days = [r[0] for r in con.execute("select distinct batch_date from trips order by 1").fetchall()]
    ref = [d for d in days if (d.year, d.month) == (2024, 1)]
    good = [d for d in days if d not in ref]
    have = set(days)
    usable = [d for d in good if (d - (ref[1] - ref[0]) * 7) in have]  # stale damage needs last week's data
    dmg = [usable[i * (len(usable) - 1) // 14] for i in range(15)]
    raw = {"simple": load_suite(ROOT / "checks/simple/checks.json")}
    raw |= {"ai_" + p.stem: load_suite(p) for p in sorted((ROOT / "checks/ai").glob("*.json"))}
    bad = defaultdict(set)
    for d in ref:
        con.execute("create or replace temp table batch as select * from trips where batch_date = ?", [d])
        for s in raw: bad[s] |= failed_checks(con, raw[s])
    suites = {s: [c for c in v if c["name"] not in bad[s]] for s, v in raw.items()}
    suites |= {f"stat_k{k}": stat_suite(con, ref, k) for k in (2, 3, 4, 6)}
    g, c = evaluate(con, suites, good, dmg, LEVELS)

    summary = []
    for s in suites:
        rate = {(k, l): sum(x["caught"] for x in c if (x["suite"], x["damage"], x["level"]) == (s, k, l)) / len(dmg) for k in DAMAGE for l in LEVELS}
        gs = [x for x in g if x["suite"] == s]
        summary.append({"suite": s, "checks": len(suites[s]), "removed_on_january": len(bad[s]),
                        "false_alarm_rate": sum(x["rejected"] for x in gs) / len(gs), "mean_catch_rate": sum(rate.values()) / len(rate),
                        **{"smallest_" + k: smallest_reliable({l: rate[k, l] for l in LEVELS}) for k in DAMAGE},
                        "rates": {k: [rate[k, l] for l in LEVELS] for k in DAMAGE}})
    R = ROOT / "results"; R.mkdir(exist_ok=True)
    (R / "summary.json").write_text(json.dumps({"levels": LEVELS, "good_days": len(good), "damage_days": [str(d) for d in dmg], "suites": summary, "removed": {k: sorted(v) for k, v in bad.items()}}, indent=1))
    for name, rows in (("good_days", g), ("damaged_days", c)):
        with open(R / f"{name}.csv", "w", newline="") as f:
            w = csv.DictWriter(f, rows[0]); w.writeheader(); w.writerows({**x, "failed": ";".join(x["failed"])} for x in rows)
    pct = lambda v: "never" if v is None else f"{v:.1%}"
    lines = [f"Good later days: {len(good)}. Damaged days: {len(dmg)} per damage and level.", "",
             "| suite | checks (removed) | good days rejected | average caught | " + " | ".join(DAMAGE) + " |", "|---" * (4 + len(DAMAGE)) + "|"]
    lines += [f"| {x['suite']} | {x['checks']} ({x['removed_on_january']}) | {x['false_alarm_rate']:.0%} | {x['mean_catch_rate']:.0%} | " + " | ".join(pct(x['smallest_' + k]) for k in DAMAGE) + " |" for x in summary]
    lines += ["", "The last four columns give the smallest damage caught on at least 80% of days."]
    (R / "summary.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines)); print(f"{time.time() - t:.0f}s")

if __name__ == "__main__":
    main()
