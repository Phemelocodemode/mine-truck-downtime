"""Compare the lake with what the generator knows, test the swap ages by really driving them, and write analysis/results.md."""
import json
import sys
from pathlib import Path

import duckdb
from deltalake import DeltaTable

import world
from lake import arrow, table

ROOT = Path(__file__).resolve().parent.parent
truth = json.loads((ROOT / "data" / "truth" / "truth.json").read_text())
OUT = ROOT / "data" / "report"
con = duckdb.connect()
for layer, names in (("silver", ["dispatch", "telemetry", "jobs", "swap_times"]), ("gold", ["hours", "breakdowns", "alarms", "swap_ages"])):
    for n in names:
        con.register(n, arrow(layer, n))
one = lambda sql: con.sql(sql).fetchall()[0]
bad = 0


def check(name, ok):
    global bad
    bad += not ok
    print("ok   " if ok else "FAIL ", name)


check("every truck hour has the right status", dict(con.sql("select status, sum(hours)::int from hours group by 1").fetchall()) == {k: v for k, v in truth["hours"].items() if v})
check("the tonnes add up", int(one("select sum(tonnes) from hours")[0]) == truth["tonnes"])
check("every repair job is there, with the right part", one("select count(*) from jobs")[0] == truth["jobs"] and dict(con.sql("select part, count(*) from jobs where broke group by 1").fetchall()) == truth["failures"])
check("one reading for each truck and hour", one("select count(*), count(distinct (truck_id, read_at)) from telemetry") == (truth["readings"],) * 2)
check("every raw file was loaded once, and the corrections came in as updates", table("silver", "telemetry").version() >= 1 and all(len(set(arrow("bronze", n)["_file"].to_pylist())) == 24 for n in ("dispatch", "telemetry", "workshop")))
old = DeltaTable(str(ROOT / "data" / "lake" / "silver" / "telemetry"), version=0).to_pyarrow_table(engine="datafusion")
check(f"time travel: version 0 still shows year one only ({len(old):,} readings)", 0 < len(old) < truth["readings"])
wild = one("select count(*) filter (brake_temp > 125 or brake_temp < 20 or turbo_temp > 150 or turbo_temp < 30) from telemetry")[0]
check(f"no Fahrenheit or stuck readings left ({wild} odd ones, {truth['uncorrected']} wrong readings had no correction yet)", wild <= truth["uncorrected"])

# The swap ages come from the first year. Now the made-up trucks drive the second year with them, with the same luck.
best = dict(con.sql("select part, arg_min(age, lost_per_1000) from swap_ages where part <> 'Electrical' group by 1").fetchall())


def year_two(w):
    s = w["state"][world.TEST:]
    hauled = (s == 0).sum()
    j = w["jobs"][w["jobs"].start.ge(world.TEST) & w["jobs"].start.lt(len(world.HOURS))]
    return hauled, float(w["tonnes"][world.TEST:].sum()), {p: 1000 * float((x.end - x.start).sum()) / hauled for p, x in j.groupby("part")}, [(float((s == i).mean() * 24)) for i in range(len(world.STATES))], j.part.value_counts().to_dict()


a, b = year_two(world.build()), year_two(world.build(best))
rows = []
for p in world.PARTS:
    guess = one(f"select min(lost_per_1000), any_value(today_per_1000) from swap_ages where part = '{p}'")
    rows.append((p, best.get(p), guess[1], a[2][p], guess[0] if p in best else guess[1], b[2][p], int(a[4][p]), int(b[4][p])))
    if p in best:
        check(f"{p}: swap at {best[p]:,} hours. Predicted {guess[0]:.0f} hours down per 1,000, and {b[2][p]:.0f} when the trucks really drive it (today {a[2][p]:.0f})", abs(guess[0] - b[2][p]) < .3 * a[2][p] and b[2][p] < a[2][p])
extra = b[1] / a[1] - 1
print(f"replay: {extra:+.1%} tonnes, breakdown and swap hours a day {a[3][5] + a[3][6]:.2f} -> {b[3][5] + b[3][6]:.2f}")
con.sql("create table replay (part varchar, swap_age int, today_predicted double, today_real double, new_predicted double, new_real double, parts_today int, parts_new int)")
con.executemany("insert into replay values (?, ?, ?, ?, ?, ?, ?, ?)", rows)
con.sql(f"create table replay_total as select {extra} as extra_tonnes_share, {(b[1] - a[1]) / 1e6} as extra_mt, {a[3][5] + a[3][6]} as down_today, {b[3][5] + b[3][6]} as down_new")
for t in ("replay", "replay_total"):
    con.sql(f"copy {t} to '{(OUT / t).as_posix()}.parquet' (format parquet)")

lines = ["# Results", "", "Written by `pipeline/check_results.py` from `analysis/queries.sql`.", ""]
for part in (ROOT / "analysis" / "queries.sql").read_text(encoding="utf-8").split(";\n"):
    if part.strip():
        head, sql = part.strip().split("\n", 1)
        title, *cols = [x.strip() for x in head.removeprefix("--").split("|")]
        lines += [f"## {title}", "", "| " + " | ".join(cols) + " |", "|" + "---|" * len(cols), *("| " + " | ".join("-" if v is None else str(v) for v in r) + " |" for r in con.sql(sql).fetchall()), ""]
(ROOT / "analysis" / "results.md").write_text("\n".join(lines), encoding="utf-8", newline="\n")
print("results: analysis/results.md written")
sys.exit(bad > 0)
