"""A made-up open-pit iron ore mine: 48 haul trucks, hour by hour, December 2024 to November 2026. Nothing in here is real.

Built into it, for the pipeline to find:
  1. Every truck loses hours to queues, services, shift changes, rain and breakdowns.
  2. Brake pumps and turbos run hot for a day or three before they fail. But everything runs hot on a hot day, so a fixed
     temperature limit gives false alarms.
  3. Brake pumps, turbos and tyres wear out, so an early swap helps. Electrical faults come at random, so it doesn't.
"""
import numpy as np
import pandas as pd

SEED = 7207
TRUCKS = 48
HOURS = pd.date_range("2024-12-01", "2026-12-01", freq="h", inclusive="left")
TEST = int((HOURS < "2025-12-01").sum())                    # the second year starts here
STATES = ["Hauling", "Queueing", "Shift change", "Service", "Rain", "Breakdown", "Planned swap"]
#         life in hauling hours, wear (1 = random), hours down after a breakdown, hours for a planned swap
PARTS = {"Brake pump": (1_500, 3.2, 72, 10),
         "Turbo":      (3_100, 2.8, 140, 24),
         "Tyres":      (3_600, 4.0, 36, 8),
         "Electrical": (900,   1.0, 14, 6)}
WARNS = {"Brake pump": .82, "Turbo": .78}                   # share of failures that run hot first


def build(swap_at=None):
    """swap_at: {part: hauling hours}, a swap rule for the second year. The same luck, with other decisions."""
    rng = np.random.default_rng(SEED)
    n, names = len(HOURS), list(PARTS)
    luck = {p: rng.weibull(PARTS[p][1], (TRUCKS, 80)) * PARTS[p][0] for p in names}
    spread = {p: rng.lognormal(0, .35, (TRUCKS, 80)) for p in names}
    warns = {p: rng.random((TRUCKS, 80)) < w for p, w in WARNS.items()}
    lead = {p: rng.uniform(22, 80, (TRUCKS, 80)) for p in WARNS}
    old = np.where(np.arange(TRUCKS) < 12, .78, 1.05)       # the first 12 trucks are an older model: parts last less long
    for p in ("Brake pump", "Turbo"):
        luck[p] *= old[:, None]
    u_queue, u_long = rng.random((n, TRUCKS)), rng.random((n, TRUCKS))
    day = np.arange(n) // 24
    month = HOURS.month.to_numpy()
    wet = np.repeat(rng.random(n // 24 + 1) < np.array([0, .16, .15, .11, .05, .02, .01, .01, .01, .02, .05, .09, .13])[HOURS[::24].month.to_numpy().tolist() + [1]], 24)[:n]
    storm = wet & (HOURS.hour.to_numpy() >= 14) & (HOURS.hour.to_numpy() < 14 + rng.integers(2, 6, n // 24 + 1)[day])
    air = 19 + 8.5 * np.cos((month - 1) / 12 * 2 * np.pi) + 7 * np.sin((HOURS.hour.to_numpy() - 9) / 24 * 2 * np.pi) + np.repeat(rng.normal(0, 3.6, n // 24 + 1), 24)[:n]
    age = {p: rng.uniform(0, .8, TRUCKS) * PARTS[p][0] * (1 if p != "Electrical" else 0) for p in names}
    first_age = {p: age[p].copy() for p in names}
    luck_now = {p: 0 * np.arange(TRUCKS) for p in names}
    for p in names:                                         # nothing is already past its life on day one
        luck[p][:, 0] = np.maximum(luck[p][:, 0], age[p] + 30)
    state = np.zeros((n, TRUCKS), np.int8)
    hot = {p: np.zeros((n, TRUCKS), np.float32) for p in WARNS}
    down, kind = np.zeros(TRUCKS, int), np.zeros(TRUCKS, np.int8)
    since = rng.uniform(0, 500, TRUCKS)
    jobs = []
    for h in range(n):
        s = np.zeros(TRUCKS, np.int8)
        busy = down > 0
        s[busy] = kind[busy]
        free = ~busy
        if HOURS[h].hour in (6, 14, 22):
            s[free] = 2
        elif storm[h]:
            s[free] = 4
        else:
            s[free & (u_queue[h] < .185)] = 1
        haul = s == 0
        since += haul
        for p in names:
            age[p] = age[p] + haul
            i = luck_now[p]
            left = luck[p][np.arange(TRUCKS), i] - age[p]
            if p in WARNS:
                w = warns[p][np.arange(TRUCKS), i] & (left < lead[p][np.arange(TRUCKS), i])
                hot[p][h] = np.where(w, 2 + 13 * np.clip(1 - left / lead[p][np.arange(TRUCKS), i], 0, 1), 0)
            fail = haul & (left <= 0)
            early = np.zeros(TRUCKS, bool)
            if swap_at and h >= TEST and p in swap_at:
                early = haul & ~fail & (age[p] >= swap_at[p]) & (down == 0)
            for t in np.flatnonzero(fail | early):
                hours = max(2, int(round((PARTS[p][2] if fail[t] else PARTS[p][3]) * spread[p][t, i[t]])))
                jobs.append((t, p, h + 1, h + 1 + hours, bool(fail[t]), float(age[p][t])))
                down[t], kind[t] = max(down[t], 0) + hours + 1, 5 if fail[t] else 6
                age[p][t] = 0
                luck_now[p][t] += 1
        due = (since >= 500) & (down == 0) & haul
        down[due], kind[due] = 9, 3
        since[due] = 0
        state[h] = s
        down = np.maximum(down - 1, 0)
    temp = {p: b + .55 * air[:, None] + np.where(state == 0, 9, np.where(state == 1, 3, -14)) + rng.normal(0, 2.8, (n, TRUCKS)) + rng.normal(0, 1.9, TRUCKS) + hot[p]
            for p, b in (("Brake pump", 62), ("Turbo", 78))}
    loads = np.where(state == 0, rng.poisson(2.05, (n, TRUCKS)), 0)
    tonnes = np.round(loads * rng.normal(178, 7, (n, TRUCKS)))
    return dict(state=state, temp=temp, tonnes=tonnes, loads=loads, jobs=pd.DataFrame(jobs, columns=["truck", "part", "start", "end", "broke", "age"]), air=air, first_age=first_age)


if __name__ == "__main__":
    w = build()
    print({s: round(float((w["state"] == i).mean() * 24), 2) for i, s in enumerate(STATES)})
    j = w["jobs"]
    print(j.groupby("part").agg(n=("age", "size"), age=("age", "median")), w["tonnes"].sum() / 1e6)
    x = build({"Brake pump": 700, "Turbo": 1600})
    print({s: (round(float((w["state"][TEST:] == i).mean() * 24), 2), round(float((x["state"][TEST:] == i).mean() * 24), 2)) for i, s in enumerate(STATES)}, x["tonnes"][TEST:].sum() / w["tonnes"][TEST:].sum())
