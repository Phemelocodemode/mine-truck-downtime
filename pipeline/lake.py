"""Three layers of Delta tables. Bronze keeps every line as it came, silver is clean, gold answers the questions.

python pipeline/lake.py --until 2025-11     load only the files up to a month (the next run picks up the rest)
"""
import sys
from pathlib import Path

import duckdb
import pyarrow as pa
import pyarrow.compute
import pyarrow.csv as pc
from deltalake import DeltaTable, write_deltalake

ROOT = Path(__file__).resolve().parent.parent
RAW, LAKE, SQL = ROOT / "data" / "raw", ROOT / "data" / "lake", ROOT / "sql"
KEYS = {"dispatch": ["truck_id", "from_time"], "telemetry": ["truck_id", "read_at"], "jobs": ["job_no"]}
SOURCE = {"dispatch": "dispatch", "telemetry": "telemetry", "jobs": "workshop"}


def table(layer, name):
    p = str(LAKE / layer / name)
    return DeltaTable(p) if DeltaTable.is_deltatable(p) else None


def arrow(layer, name):
    return table(layer, name).to_pyarrow_table(engine="datafusion")


def bronze(until):
    """Append the files that the table has not seen. Returns the new lines of each source."""
    fresh = {}
    for name in SOURCE.values():
        t = table("bronze", name)
        seen = set(pa.compute.unique(t.to_pyarrow_table(columns=["_file"], engine="datafusion")["_file"]).to_pylist()) if t else set()
        parts = []
        for f in sorted(RAW.glob(f"{name}_*.csv.gz")):
            if f.name not in seen and f.name.split("_")[1][:7] <= until:
                cols = pc.open_csv(f).schema.names
                x = pc.read_csv(f, convert_options=pc.ConvertOptions(column_types={c: pa.string() for c in cols}))
                parts.append(x.append_column("_file", pa.array([f.name] * len(x))).append_column("_line", pa.array(range(len(x)), pa.int64())))
        if parts:
            fresh[name] = pa.concat_tables(parts)
            write_deltalake(str(LAKE / "bronze" / name), fresh[name], mode="append")
        print(f"bronze {name}: {len(parts)} new files, {sum(map(len, parts)):,} lines")
    return fresh


def silver(fresh):
    con = duckdb.connect()
    for f in ("trucks", "parts_on_day_one", "swap_times"):
        write_deltalake(str(LAKE / "silver" / f), pc.read_csv(RAW / f"{f}.csv.gz"), mode="overwrite")
        con.register(f, arrow("silver", f))
    for name, src in SOURCE.items():
        if src not in fresh:
            print(f"silver {name}: nothing new")
            continue
        con.register(src, fresh[src])
        clean = con.sql((SQL / f"silver_{name}.sql").read_text(encoding="utf-8")).to_arrow_table()
        t = table("silver", name)
        if t is None:
            write_deltalake(str(LAKE / "silver" / name), clean)
            print(f"silver {name}: {len(clean):,} added")
        else:                                               # a corrected reading replaces the old one
            r = (t.merge(clean, " and ".join(f"t.{k} = s.{k}" for k in KEYS[name]), source_alias="s", target_alias="t")
                 .when_matched_update_all().when_not_matched_insert_all().execute())
            print(f"silver {name}: {r['num_target_rows_inserted']:,} added, {r['num_target_rows_updated']:,} updated, now at version {t.version()}")


def gold():
    con = duckdb.connect()
    con.sql("set memory_limit = '1500MB'")
    for f in ("trucks", "parts_on_day_one", "swap_times", *SOURCE):
        con.register(f, arrow("silver", f))
    out = ROOT / "data" / "report"
    out.mkdir(exist_ok=True, parents=True)
    for f in sorted(SQL.glob("gold_*.sql")):
        name = f.stem.split("_", 2)[2]
        con.sql(f"create table {name} as {f.read_text(encoding='utf-8')}")
        x = con.table(name).to_arrow_table()
        write_deltalake(str(LAKE / "gold" / name), x, mode="overwrite", schema_mode="overwrite")
        con.sql(f"copy {name} to '{(out / name).as_posix()}.parquet' (format parquet)")     # for Power BI
        print(f"gold {name}: {len(x):,} rows")


if __name__ == "__main__":
    until = sys.argv[sys.argv.index("--until") + 1] if "--until" in sys.argv else "9999"
    silver(bronze(until))
    gold()
