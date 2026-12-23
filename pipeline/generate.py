"""Write the files that three systems would send each month, with the usual mess.

dispatch   one line each time a truck changes what it does, local time, truck names typed in three ways
telemetry  hourly temperatures in UTC. The old trucks send Fahrenheit, some readings are missing, stuck or sent twice,
           and some are corrected in the next month's file
workshop   repair jobs, with the part written the way each mechanic likes to write it
"""
import gzip
import json
import shutil
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.csv as pc

import world

ROOT = Path(__file__).resolve().parent.parent
RAW, TRUTH = ROOT / "data" / "raw", ROOT / "data" / "truth"
CODE = np.array(["HAUL", "QUEUE", "SHIFT", "SVC", "RAIN", "BD", "PM"])
WORDS = {"Brake pump": ["Brake pump", "BRK PMP", "brake hyd pump"], "Turbo": ["Turbo", "TURBOCHARGER", "turbo unit"],
         "Tyres": ["Tyres", "TYRE SET", "tires"], "Electrical": ["Electrical", "ELEC FAULT", "wiring"]}


def save(df, name):
    with gzip.GzipFile(RAW / name, "wb", compresslevel=1, mtime=0) as f:
        pc.write_csv(pa.Table.from_pandas(df, preserve_index=False), f)


def main():
    for d in (RAW, TRUTH):
        shutil.rmtree(d, ignore_errors=True)
        d.mkdir(parents=True)
    w = world.build()
    rng = np.random.default_rng(world.SEED + 1)
    n, k = w["state"].shape
    month = world.HOURS.strftime("%Y-%m").to_numpy()
    hour, truck = np.repeat(np.arange(n), k), np.tile(np.arange(k), n)
    ways = [lambda t: f"HT-{t + 1:02d}", lambda t: f"ht{t + 1}", lambda t: f"HT {t + 1:02d}"]
    named = np.array([[f(t) for f in ways] for t in range(k)])

    s = w["state"]
    new = np.ones((n, k), bool)
    new[1:] = (s[1:] != s[:-1]) | (month[1:] != month[:-1])[:, None]
    run = np.cumsum(new, axis=0)
    e = pd.DataFrame(dict(truck=truck, hour=hour, run=run.ravel(), state=s.ravel(), loads=w["loads"].ravel(), tonnes=w["tonnes"].ravel()))
    e = e.groupby(["truck", "run"], as_index=False).agg(hour=("hour", "first"), hours=("hour", "size"), state=("state", "first"), loads=("loads", "sum"), tonnes=("tonnes", "sum"))
    e["month"] = month[e.hour]
    for m, x in e.groupby("month"):
        x = x.sort_values(["hour", "truck"])
        save(pd.DataFrame(dict(truck=named[x.truck, rng.integers(0, 3, len(x))], from_time=world.HOURS[x.hour].strftime("%Y/%m/%d %H:%M"), status=CODE[x.state], loads=x.loads, tonnes=x.tonnes.astype(int))), f"dispatch_{m}.csv.gz")

    t = pd.DataFrame(dict(truck=truck, hour=hour, brake=w["temp"]["Brake pump"].ravel(), turbo=w["temp"]["Turbo"].ravel()))
    t = t[rng.random(len(t)) > .012]                                            # the radio was down
    old = (t.truck < 12).to_numpy()
    for c in ("brake", "turbo"):
        t[c] = np.where(old, t[c] * 9 / 5 + 32, t[c]).round(1)
    u = rng.random(len(t))
    t.loc[u < .002, "brake"] = 0.0                                              # stuck sensors
    t.loc[(u > .002) & (u < .004), "turbo"] = 999.0
    t["sent"] = pd.factorize(month)[0][t.hour]
    fix = t[(u > .1) & (u < .105)].copy()                                       # wrong now, corrected next month
    t.loc[fix.index, "brake"] = (fix.brake * 1.4).round(1)
    fix["sent"] += 1
    twice = t.sample(frac=.004, random_state=3)
    a = pd.concat([t, fix[fix.sent < 24], twice], ignore_index=True)
    lost_fix = fix[fix.sent >= 24]                                              # the last month has no next file
    utc = (world.HOURS - pd.Timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M:%SZ").to_numpy()
    for i, m in enumerate(pd.unique(month)):
        x = a[a.sent == i].sort_values(["hour", "truck"], kind="stable")
        save(pd.DataFrame(dict(truck_id=x.truck + 1, read_at=utc[x.hour], brake_oil_temp=x.brake, exhaust_temp=x.turbo)), f"telemetry_{m}.csv.gz")

    j = w["jobs"].sort_values("start").reset_index(drop=True)
    j["job"] = np.arange(len(j)) + 40_001
    j = j[j.start < n]
    stamp = lambda h: world.HOURS[0] + pd.to_timedelta(h, unit="h")
    for m, x in j.groupby(month[j.start]):
        save(pd.DataFrame(dict(job_no=x.job, truck=named[x.truck, rng.integers(0, 3, len(x))], part=[WORDS[p][r] for p, r in zip(x.part, rng.integers(0, 3, len(x)))],
                               opened=stamp(x.start).dt.strftime("%d-%b-%Y %H:%M"), closed=stamp(x.end).dt.strftime("%d-%b-%Y %H:%M"), job_type=np.where(x.broke, "BD", "PM"))), f"workshop_{m}.csv.gz")
    save(pd.DataFrame(dict(truck_id=np.arange(k) + 1, model=np.where(np.arange(k) < 12, "Older (2012)", "Newer (2019)"), unit=np.where(np.arange(k) < 12, "F", "C"))), "trucks.csv.gz")
    save(pd.DataFrame([(t_ + 1, p, round(float(a_[t_]))) for p, a_ in w["first_age"].items() for t_ in range(k)], columns=["truck_id", "part", "hours_on_part"]), "parts_on_day_one.csv.gz")
    save(pd.DataFrame([(p, v[3]) for p, v in world.PARTS.items()], columns=["part", "planned_hours"]), "swap_times.csv.gz")
    truth = dict(hours={s_: int((s == i).sum()) for i, s_ in enumerate(world.STATES)}, tonnes=int(w["tonnes"].sum()), jobs=len(j), readings=len(t), uncorrected=len(lost_fix),
                 life={p: dict(scale=v[0], shape=v[1]) for p, v in world.PARTS.items()}, failures=j[j.broke].part.value_counts().to_dict())
    (TRUTH / "truth.json").write_text(json.dumps(truth, indent=1))
    files = list(RAW.iterdir())
    print(f"generate: {len(files)} files, {sum(f.stat().st_size for f in files) / 1e6:.0f} MB, {len(e):,} dispatch lines, {len(a):,} telemetry lines, {len(j):,} jobs")


if __name__ == "__main__":
    main()
