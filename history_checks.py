"""Checks written from January's history alone, after Auto-Validate-by-History (Tu et al., KDD 2023).

Our own implementation from the paper; the authors' code is not public. For each column: measure 31 January days with
many metrics, propose limits around each metric's mean, estimate each limit's false alarm rate from the paper's bounds, and
pick the limits that notice most of the paper's own synthetic errors within a false alarm budget.
Everything is a SQL expression over one day, so the study's locked scoring code can run it.

Differences from the paper: no time-series differencing (the checks must keep working for months without refitting);
distances use a grid of 20 quantiles or the 50 commonest values; nulls are injected as well as the paper's zeros and empty strings;
row count is judged on every column, as in the paper, but kept once. Dates and timestamps are skipped, as the paper covers
numbers and text only. `SKIP` holds a running counter that no user would limit to January's range.
"""
import math
from statistics import NormalDist
import numpy as np

SKIP = {"block_number"}
NUMERIC = ("DOUBLE", "BIGINT", "INTEGER")
BETAS = np.concatenate([np.arange(2, 5, .25), np.arange(5, 50, 1.)])  # limits, in standard deviations
q = lambda s: "'" + str(s).replace("'", "''") + "'"


def metrics(con, c, numeric):
    """{name: (kind, sql)}. kind: "clt", "any", or "distance" (never negative, only an upper limit). Distances compare with table `ref`."""
    m = {"row_count": ("clt", "count(*)"), "complete_ratio": ("clt", f"count({c}) / count(*)"), "unique_ratio": ("any", f"count(distinct {c}) / count(*)")}
    if numeric:
        m |= {n: ("clt" if n == "avg" else "any", f"{n}({c})") for n in ("min", "max", "avg", "median", "sum")}
        m["range"] = ("any", f"max({c}) - min({c})")
        mean, sd, grid = con.execute(f"select avg({c}), stddev_samp({c}), quantile_disc({c}, {[i / 20 for i in range(20)]}) from ref").fetchone()
        grid = sorted(set(grid or []))
        if grid:
            share = con.execute(f"select {', '.join(f'avg(({c} <= {g!r})::int)' for g in grid)} from ref where {c} is not null").fetchone()
            gaps = [f"abs(avg(case when {c} is not null then ({c} <= {g!r})::int end) - {p!r})" for g, p in zip(grid, share)]
            m["ks"] = ("distance", f"greatest({', '.join(gaps)})" if len(gaps) > 1 else gaps[0])
            if len(grid) > 1: m["emd"] = ("distance", " + ".join(f"{b - a!r} * {g}" for a, b, g in zip(grid, grid[1:], gaps)))
            if sd: m["cohen_d"] = ("distance", f"abs(avg({c}) - {mean!r}) / {sd!r}")
    else:
        m["distinct"] = ("any", f"count(distinct {c})")
        for n, e in {"str_len": f"length({c})", "char_len": f"length(regexp_replace({c}, '[^A-Za-z]', '', 'g'))", "digit_len": f"length(regexp_replace({c}, '[^0-9]', '', 'g'))",
                     "punc_len": f"length(regexp_replace({c}, '[A-Za-z0-9 ]', '', 'g'))"}.items():
            m[n] = ("clt", f"avg({e})")
        top = con.execute(f"select {c}, count(*) / (select count({c}) from ref) from ref where {c} is not null group by 1 order by 2 desc, 1 limit 50").fetchall()
        gaps = [f"abs(count(*) filter (where {c} = {q(v)}) / count({c}) - {p!r})" for v, p in top]
        if gaps:
            m["l1"] = ("distance", " + ".join(gaps))
            m["linf"] = ("distance", f"greatest({', '.join(gaps)})" if len(gaps) > 1 else gaps[0])
    return m


def issues(c, numeric, neighbour):
    """The paper's synthetic errors (Appendix B) as SQL selecting column `c` from `ref`, whose rows have a random number `_u` in 0..1."""
    out = {f"schema {p}": f"select case when _u < {p} then {neighbour} else {c} end {c} from ref" for p in (.01, .1, 1.1) if neighbour}
    out |= {f"null {p}": f"select case when _u < {p} then null else {c} end {c} from ref" for p in (.01, .5, 1.1)}
    out |= {f"empty {p}": f"select case when _u < {p} then {0 if numeric else q('')} else {c} end {c} from ref" for p in (.01, .5, 1.1)}
    out |= {f"rows x{f}": f"select {c} from ref, range({f})" for f in (2, 10)} | {f"rows x{f}": f"select {c} from ref where _u < {f}" for f in (.5, .1)}
    for p in (.1, .5):
        for name, way in (("first", "asc"), ("last", "desc")):
            out[f"{name} {p}"] = f"select {c} from (select {c} from ref order by {c} {way} limit (select greatest(1, count(*) * {p})::bigint from ref)), range({round(1 / p)})"
    if numeric:
        return out | {f"unit x{k}": f"select {c} * {k} as {c} from ref" for k in (10, 100, 1000)}
    swap = f"case when {c} = upper({c}) then lower({c}) else upper({c}) end"
    turn = lambda p: f"case when _u < {p} then translate({c}, 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789', 'BCDEFGHIJKLMNOPQRSTUVWXYZAbcdefghijklmnopqrstuvwxyza1234567890') else {c} end"
    return (out | {f"case {p}": f"select case when _u < {p} then {swap} else {c} end {c} from ref" for p in (.01, .1, 1.1)}
            | {f"typo {p}": f"select {turn(p)} {c} from ref" for p in (.01, .1, 1.1)}
            | {f"extra {p}": f"select case when _u < {p} then {c} || '#' else {c} end {c} from ref" for p in (.1, .5)}
            | {f"cut {p}": f"select case when _u < {p} then left({c}, length({c}) - 1) else {c} end {c} from ref" for p in (.1, .5)}
            | {f"space {p}": f"select case when _u < {p} then {c} || ' ' else {c} end {c} from ref" for p in (.1, .5, 1.1)})


def limits(kind, history):
    """[(low, high, estimated false alarm rate)] for one metric."""
    v = np.array([x for x in history if x is not None], float)
    if len(v) < 10: return []
    mean, sd = float(v.mean()), float(v.std())
    if sd <= 1e-9 * max(1, abs(mean)):
        pad = 1e-6 * max(1, abs(mean))
        return [(mean - pad, mean + pad, 0.0)]
    out = []
    for b in map(float, BETAS):
        if kind == "distance": out.append((None, mean + b * sd, 1 / (1 + b * b)))  # Cantelli
        else:
            out.append((mean - b * sd, mean + b * sd, 1 / (b * b)))  # Chebyshev
            if kind == "clt": out.append((mean - b * sd, mean + b * sd, 2 * (1 - NormalDist().cdf(b))))
    return out


def choose(options, budget):
    """options: [(metric, low, high, false alarms, set of errors noticed)]. The paper's greedy choice, or the best single limit if that notices more."""
    left, picked, seen, spent = list(options), [], set(), 0.0
    while left:
        best = max(left, key=lambda o: (len(o[4] - seen) / o[3] if o[3] else math.inf if o[4] - seen else 0, -o[3]))
        if not best[4] - seen: break
        if spent + best[3] <= budget:
            picked.append(best); seen |= best[4]; spent += best[3]
            left = [o for o in left if o[0] != best[0]]
        else: left.remove(best)
    single = max((o for o in options if o[3] <= budget), key=lambda o: (len(o[4]), -o[3]), default=None)
    return [single] if single and len(single[4]) > len(seen) else picked


def write(con, jan, budget):
    """The checks for one dataset. Reads only January."""
    con.execute("create or replace temp table jan as select *, hash(rid, 11) / 18446744073709551616.0 _u from rows where month(batch_date) = 1")
    cols = [(n, t in NUMERIC) for n, t, *_ in con.execute("describe select * exclude (rid, batch_date) from rows").fetchall() if (t in NUMERIC or t == "VARCHAR") and n not in SKIP]
    day = lambda d: con.execute("create or replace temp table ref as select * from jan where batch_date = ?", [d])
    suite = {}
    for c, numeric in cols:
        same = [n for n, k in cols if k == numeric]
        neighbour = same[(same.index(c) + 1) % len(same)] if len(same) > 1 else None
        history = {}
        for before, d in zip([None, *jan], jan):  # a distance compares each day with the day before
            day(before or d)
            m = metrics(con, c, numeric)
            row = con.execute(f"select {', '.join(s for _, s in m.values())} from jan where batch_date = ?", [d]).fetchone()
            for n, x in zip(m, row):
                if before or m[n][0] != "distance": history.setdefault(n, []).append(x)
        day(jan[-1])
        m = metrics(con, c, numeric)
        broken = {}
        for name, sql in issues(c, numeric, neighbour).items():
            broken[name] = dict(zip(m, con.execute(f"select {', '.join(s for _, s in m.values())} from ({sql})").fetchone()))
        options = []
        for n, (kind, sql) in m.items():
            for low, high, alarms in limits(kind, history.get(n, [])):
                hit = {i for i, x in broken.items() if x[n] is None or x[n] > high or (low is not None and x[n] < low)}
                options.append((n, low, high, alarms, hit))
        for n, low, high, *_ in choose(options, budget):
            sql = f"({m[n][1]}) <= {high!r}" if low is None else f"({m[n][1]}) between {low!r} and {high!r}"
            suite.setdefault(sql, f"{c}_{n}")
    return [{"name": n, "sql": s} for s, n in suite.items()]
