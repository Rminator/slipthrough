"""Download the study 3 datasets and build one table of daily batches each. `python prepare_study3.py`, or name some of them."""
import re, sys, urllib.request, zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import duckdb
from study3 import FINGERPRINT, fingerprint

DATA = Path(__file__).parent / "data"
MONTHS = ("2026-01", "2026-02", "2026-03", "2026-07")  # January is what check writers see
BTC = "https://aws-public-blockchain.s3.us-east-2.amazonaws.com/"
BTC_COLS = ["block_number", "index", "block_timestamp", "version", "size", "virtual_size", "lock_time", "input_count",
            "output_count", "is_coinbase", "input_value", "output_value", "fee"]
BTS = "https://transtats.bts.gov/PREZIP/On_Time_Reporting_Carrier_On_Time_Performance_1987_present_{}_{}.zip"
GHCN = "https://noaa-ghcn-pds.s3.amazonaws.com/csv.gz/by_year/2026.csv.gz"


def bitcoin(con):
    import fsspec, pyarrow.parquet as pq
    keys = []
    for m in MONTHS:
        xml = urllib.request.urlopen(f"{BTC}?list-type=2&prefix=v1.0/btc/transactions/date={m}&max-keys=1000").read().decode()
        keys += re.findall(r"<Key>([^<]+\.parquet)</Key>", xml)

    def fetch(key):
        out = DATA / "bitcoin" / (re.search(r"date=([\d-]+)", key)[1] + "_" + key.rsplit("/", 1)[1][:10] + ".parquet")
        if not out.exists():
            with fsspec.open(BTC + key, block_size=2**20, cache_type="readahead") as f:
                t = pq.read_table(f, columns=BTC_COLS)  # reads only these columns, about 2% of the file
            pq.write_table(t, out.with_suffix(".part"))
            out.with_suffix(".part").rename(out)
    (DATA / "bitcoin").mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(8) as ex:
        list(ex.map(fetch, keys))
    con.execute(f"""create or replace table rows as select * exclude (index), index as tx_index, block_timestamp::date batch_date,
        block_number * 100000 + index rid from '{DATA}/bitcoin/*.parquet' where hash(block_number, index) % 4 = 0
        order by batch_date, rid""")  # a fixed quarter of the transactions


def weather(con):
    """NOAA keeps revising its file, so the study uses the copy saved in the repository. Delete it to rebuild from NOAA."""
    saved = Path(__file__).parent / "snapshots/weather_2026.parquet"
    if saved.exists():
        con.execute(f"create or replace table rows as select * from '{saved}' order by batch_date, rid")
        return
    f = DATA / "ghcn_2026.csv.gz"
    if not f.exists():
        urllib.request.urlretrieve(GHCN, f.with_suffix(".part"))
        f.with_suffix(".part").rename(f)
    el = {"tmax": 10, "tmin": 10, "prcp": 10, "snow": 1, "snow_depth": 1}
    code = {"snow_depth": "SNWD"}
    cols = ", ".join(f"max(v) filter (where e = '{code.get(c, c.upper())}') / {d}.0 as {c}" for c, d in el.items())
    con.execute(f"""create or replace table rows as select *, row_number() over (order by batch_date, station_id) rid from (
        select s station_id, d obs_date, d batch_date, any_value(src order by e) source, max(t) obs_time, {cols}
        from (select column0 s, strptime(column1, '%Y%m%d')::date d, column2 e, column3::double v, column6 src, column7::int t
              from read_csv('{f}', header = false, all_varchar = true))
        where strftime(d, '%Y-%m') in {MONTHS} and e in ('TMAX', 'TMIN', 'PRCP', 'SNOW', 'SNWD') group by s, d)
        where tmax is not null and tmin is not null  -- stations that measure temperature
        order by batch_date, rid""")


FLIGHT_COLS = {  # our name: (name in the file, type)
    "flight_date": ("FlightDate", "date"), "airline": ("Reporting_Airline", "varchar"), "flight_number": ("Flight_Number_Reporting_Airline", "int"),
    "origin": ("Origin", "varchar"), "dest": ("Dest", "varchar"), "sched_dep_time": ("CRSDepTime", "int"), "dep_time": ("DepTime", "int"),
    "dep_delay": ("DepDelay", "double"), "taxi_out": ("TaxiOut", "double"), "taxi_in": ("TaxiIn", "double"),
    "sched_arr_time": ("CRSArrTime", "int"), "arr_time": ("ArrTime", "int"), "arr_delay": ("ArrDelay", "double"),
    "cancelled": ("Cancelled", "double"), "diverted": ("Diverted", "double"), "sched_minutes": ("CRSElapsedTime", "double"),
    "actual_minutes": ("ActualElapsedTime", "double"), "air_minutes": ("AirTime", "double"), "distance": ("Distance", "double")}


def flights(con):
    folder = DATA / "flights"
    folder.mkdir(exist_ok=True)

    def fetch(m):
        out = folder / f"{m}.csv"
        if not out.exists():
            z = folder / f"{m}.zip"
            if not z.exists():
                year, month = m.split("-")
                urllib.request.urlretrieve(BTS.format(year, int(month)), z.with_suffix(".part"))
                z.with_suffix(".part").rename(z)
            with zipfile.ZipFile(z) as f, f.open(next(n for n in f.namelist() if n.endswith(".csv"))) as src, open(out.with_suffix(".tmp"), "wb") as dst:
                while part := src.read(2**22):
                    dst.write(part)
            out.with_suffix(".tmp").rename(out)
    with ThreadPoolExecutor(4) as ex:
        list(ex.map(fetch, MONTHS))
    cols = ", ".join(f'nullif("{src}", \'\')::{t} as {c}' for c, (src, t) in FLIGHT_COLS.items())
    con.execute(f"""create or replace table rows as select *, flight_date batch_date,
        row_number() over (order by flight_date, sched_dep_time, airline, flight_number, origin, dest) rid
        from (select {cols} from read_csv('{folder}/*.csv', header = true, all_varchar = true)) order by batch_date, rid""")


if __name__ == "__main__":
    DATA.mkdir(exist_ok=True)
    makers = {"weather": weather, "flights": flights, "bitcoin": bitcoin}
    for name in sys.argv[1:] or makers:
        con = duckdb.connect(str(DATA / f"{name}.duckdb"))
        makers[name](con)
        con.close()
        print(name, "ready" if fingerprint(name) == FINGERPRINT[name] else f"DIFFERS from the study's data: {fingerprint(name)}")
