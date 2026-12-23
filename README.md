# Haul trucks: where the hours go, which breakdowns you can see coming, and when to swap a part

A small lakehouse and Power BI report for a made-up open-pit iron ore mine: 48 haul trucks, hour by hour, December 2024 to
November 2026. Built with Python, **Delta Lake**, **DuckDB** and **Power BI**.

**The data is synthetic.** `pipeline/world.py` invents every truck, reading and repair. No real mine is involved. Built with
AI assistance (Claude Code).

![Power BI: where do the 24 hours go](docs/report-page-1.png)

## The main findings

**1. Two parts cause 80% of the repair time.** A truck hauls for 15.2 hours a day and stands broken for 2.2. Brake pumps and
turbos take 80% of those hours. Electrical faults happen most often, but they are quick to fix.

**2. Compare a truck with the other trucks, not with a fixed limit.** On a hot day every truck runs hot. Both alarms were set
on year one, to give at most five false alarms a month, and tested on year two. The fixed limit saw 39% of brake pump and
turbo breakdowns coming. Comparing with the other trucks in the same hour saw **80%**, about a day and a half ahead.

**3. Swap three parts early, and leave the fourth alone.** Brake pumps at 800 hauling hours, turbos at 1,400 and tyres at
1,900. When the made-up trucks drove year two again with this plan and the same luck, repair time fell from 2.2 to 1.3 hours a
day and they moved **3.9% more ore**. It costs 53% more parts. Electrical faults are random, so an early swap doesn't help.

All results: [analysis/results.md](analysis/results.md). The questions in SQL: [analysis/queries.sql](analysis/queries.sql)

## How it works

```
72 monthly files -> bronze (every line as it came) -> silver (clean, merged) -> gold (the answers) -> Power BI
```

| Part | What it does |
|---|---|
| `pipeline/generate.py` | Writes the files with the usual mess: truck names typed three ways, UTC and local time, Fahrenheit from the old trucks, stuck sensors, lines sent twice, and readings that are corrected a month later |
| `pipeline/lake.py` | Loads only the files it hasn't seen. A Delta `MERGE` puts corrections over the old readings, so running it twice changes nothing |
| `sql/silver_*.sql` | One truck name, one clock, one unit, one reading an hour |
| `sql/gold_*.sql` | The three answers |
| `pipeline/check_results.py` | Compares the answers with what the generator knows |

Three parts worth a look:

- **[`gold_3_readings.sql`](sql/gold_3_readings.sql)** compares each truck with the fleet in the same hour.
- **[`gold_5_lives.sql`](sql/gold_5_lives.sql)** counts parts that were still working at the end too. Leaving them out would
  make parts look weaker than they are.
- **[`gold_6_swap_ages.sql`](sql/gold_6_swap_ages.sql)** finds the best swap age from year one only.

## The Power BI report

[`powerbi/MineTrucks.pbip`](powerbi/) has three pages, and clicking a bar filters the page. The rock layers, trucks and
counter are drawn by DAX measures, with no custom visuals.

![Power BI: can we see it coming](docs/report-page-2.png)
![Power BI: when should we swap a part](docs/report-page-3.png)

## Limits

- I wrote the data generator, so the patterns are cleaner than in real life.
- The plan counts hours, not rands. A real mine would also weigh the price of the extra parts.
- About one in five of these breakdowns never runs hot first. A temperature alarm can't see those.
- The swap ages came out a little too hopeful: 24 hours down per 1,000 was predicted for brake pumps, and it was 28.

## Run it

Tested with Python 3.13 on Windows and Linux.

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python run.py
```

To open the report, set the `DataFolder` parameter in Power BI to the full path of your `data\report` folder.
