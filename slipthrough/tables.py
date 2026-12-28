"""The same 12 kinds of damage for any table of daily batches.

Four kinds act on whole rows and need no setup beyond a row order and one category. The other eight change
values, and each dataset says which column plays which part.
"""
from dataclasses import dataclass, field

ROW_KINDS = ("missing_block", "missing_category", "duplicated", "stale")
VALUE_KINDS = ("wrong_unit", "too_high", "zeroed", "rounded", "swapped", "shifted_time", "recoded", "blanked")
KINDS = ROW_KINDS + VALUE_KINDS


@dataclass(frozen=True)
class Table:
    """`order`: column that rows arrive in order of. `category`: SQL that picks one group of rows.
    `edits`: {kind: (SQL for rows that can carry it, {column: new value as SQL})}, one per VALUE_KINDS."""
    name: str
    order: str
    category: str
    edits: dict = field(hash=False)

    def __post_init__(self):
        if set(self.edits) != set(VALUE_KINDS):
            raise ValueError(f"{self.name}: edits must cover exactly {VALUE_KINDS}")

    def eligible(self, kind):
        if kind not in KINDS:
            raise ValueError(f"unknown damage {kind!r}")
        return self.category if kind == "missing_category" else self.edits[kind][0] if kind in self.edits else "true"

    def damage(self, con, kind, day, level, seed=0, source="rows", out="damaged"):
        """Create table `out`: `day` of `source` with a share `level` of all its rows damaged. Returns that number.

        `source` needs batch_date and a unique row id `rid`. Raises if too few rows can carry the damage."""
        able = self.eligible(kind)
        base = f"(select * from {source} where batch_date = date '{day}')"
        n, can = con.execute(f"select count(*), count(*) filter (where {able}) from {base}").fetchone()
        k = round(n * level)
        if not 0 < k <= n:
            raise ValueError(f"level {level} damages {k} of {n} rows")
        if can < k:
            raise ValueError(f"{self.name}: {can} of {n} rows on {day} can carry {kind}, need {k}")
        pick = f"(select rid from {base} where {able} order by hash(rid, {seed}), rid limit {k})"
        if kind == "missing_block":
            start = con.execute("select (hash(?, ?) % ?)::bigint", [str(day), seed, n - k + 1]).fetchone()[0]
            sql = f"""select * exclude (_n) from (select *, row_number() over (order by {self.order}, rid) - 1 _n from {base})
                      where _n < {start} or _n >= {start + k}"""
        elif kind == "missing_category":
            sql = f"select * from {base} where rid not in {pick}"
        elif kind == "duplicated":
            sql = f"select * from {base} union all select * from {base} where rid in {pick}"
        elif kind == "stale":
            old = f"(select * from {source} where batch_date = date '{day}' - 7)"
            have = con.execute(f"select count(*) from {old}").fetchone()[0]
            if have < k:
                raise ValueError(f"only {have} older rows for {day}, need {k}")
            sql = f"""select * from {base} where rid not in {pick} union all select * replace (date '{day}' as batch_date)
                      from (select * from {old} order by hash(rid, {seed}), rid limit {k})"""
        else:
            new = ", ".join(f"case when _hit then {v} else {c} end as {c}" for c, v in self.edits[kind][1].items())
            sql = f"select * exclude (_hit) replace ({new}) from (select *, rid in {pick} _hit from {base})"
        con.execute(f"create or replace temp table {out} as {sql}")
        return k


BITCOIN = Table("bitcoin", order="block_timestamp", category="version = 2", edits={
    "wrong_unit": ("fee > 0", {"fee": "fee * 1000"}),  # thousandths of a bitcoin
    "too_high": ("fee > 0", {"fee": "fee * 1.2"}),
    "zeroed": ("fee > 0", {"fee": "0"}),
    "rounded": ("output_value <> round(output_value, 2)", {"output_value": "round(output_value, 2)"}),
    "swapped": ("input_count <> output_count", {"input_count": "output_count", "output_count": "input_count"}),
    "shifted_time": ("true", {"block_timestamp": "block_timestamp + interval 1 hour"}),
    "recoded": ("version = 2", {"version": "1"}),
    "blanked": ("virtual_size is not null", {"virtual_size": "null"}),
})

WEATHER = Table("weather", order="station_id", category="source = '7'", edits={
    "wrong_unit": ("tmax is not null", {"tmax": "round(tmax * 1.8 + 32, 1)"}),  # Fahrenheit
    "too_high": ("tmax > 0 or tmax < 0", {"tmax": "round(tmax * 1.2, 1)"}),
    "zeroed": ("tmax <> 0", {"tmax": "0"}),
    "rounded": ("tmax <> round(tmax)", {"tmax": "round(tmax)"}),
    "swapped": ("tmax <> tmin", {"tmax": "tmin", "tmin": "tmax"}),
    "shifted_time": ("obs_time is not null", {"obs_time": "(obs_time + 100) % 2400"}),
    "recoded": ("source = '7'", {"source": "'C'"}),
    "blanked": ("prcp is not null", {"prcp": "null"}),
})

FLIGHTS = Table("flights", order="sched_dep_time", category="airline in ('WN', 'AA')", edits={
    "wrong_unit": ("true", {"distance": "round(distance * 1.609344)"}),  # kilometres
    "too_high": ("air_minutes is not null", {"air_minutes": "round(air_minutes * 1.2)"}),
    "zeroed": ("taxi_out > 0", {"taxi_out": "0"}),
    "rounded": ("arr_delay % 10 <> 0", {"arr_delay": "round(arr_delay, -1)"}),
    "swapped": ("taxi_out <> taxi_in", {"taxi_out": "taxi_in", "taxi_in": "taxi_out"}),
    "shifted_time": ("arr_time is not null", {"arr_time": "(arr_time + 99) % 2400 + 1"}),
    "recoded": ("cancelled = 0", {"cancelled": "1"}),
    "blanked": ("sched_minutes is not null", {"sched_minutes": "null"}),
})

TABLES = {t.name: t for t in (BITCOIN, WEATHER, FLIGHTS)}
