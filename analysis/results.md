# Results

Written by `pipeline/check_results.py` from `analysis/queries.sql`.

## Where do the 24 hours go?

| What the truck does | Hours a day |
|---|---|
| Hauling | 15.2 |
| Queueing | 3.5 |
| Shift change | 2.7 |
| Breakdown | 2.2 |
| Service | 0.2 |
| Rain | 0.2 |

## What breaks?

| Part | Breakdowns in two years | Hours down | Share of hours down |
|---|---|---|---|
| Brake pump | 416 | 31,236 | 41% |
| Turbo | 199 | 29,680 | 39% |
| Electrical | 616 | 9,344 | 12% |
| Tyres | 168 | 6,360 | 8% |

## Can we see it coming?

| Alarm | Degrees above | Breakdowns caught | False alarms a month | Hours of warning |
|---|---|---|---|---|
| Against the other trucks | 4 | 80% | 104.4 | 49 |
| Against the other trucks | 6 | 79% | 15.9 | 44 |
| Against the other trucks | 8 | 79% | 3.5 | 36 |
| Against the other trucks | 10 | 72% | 0.3 | 27 |
| Against the other trucks | 12 | 54% | 0.1 | 21 |
| Against the other trucks | 14 | 30% | 0.0 | 15 |
| Against the other trucks | 15 | 19% | 0.0 | 14 |
| Against the other trucks | 16 | 9% | 0.0 | 12 |
| Fixed limit | 4 | 88% | 380.4 | 49 |
| Fixed limit | 6 | 85% | 276.9 | 42 |
| Fixed limit | 8 | 76% | 177.0 | 38 |
| Fixed limit | 10 | 69% | 88.8 | 34 |
| Fixed limit | 12 | 58% | 29.8 | 31 |
| Fixed limit | 14 | 45% | 6.5 | 28 |
| Fixed limit | 15 | 39% | 2.5 | 26 |
| Fixed limit | 16 | 33% | 0.7 | 25 |

## Does the alarm hold up? The limit with the most breakdowns caught for at most five false alarms a month in year one, tested on year two

| Alarm | Limit | Caught, year 1 | False alarms a month, year 1 | Caught, year 2 | False alarms a month, year 2 |
|---|---|---|---|---|---|
| Against the other trucks | 8 | 77% | 3.2 | 80% | 3.8 |
| Fixed limit | 15 | 38% | 2.0 | 39% | 2.9 |

## When should we swap a part?

| Part | Swap at (hauling hours) | Hours down per 1,000, today | Predicted | When the trucks really drive it | Parts used in year 2, today | Parts used, new |
|---|---|---|---|---|---|---|
| Brake pump | 800 | 63 | 24 | 28 | 215 | 372 |
| Turbo | 1,400 | 55 | 26 | 33 | 102 | 222 |
| Electrical | - | 17 | 18 | 18 | 306 | 320 |
| Tyres | 1,900 | 10 | 6 | 6 | 78 | 161 |

## What does it bring?

| Extra tonnes in a year | More | Hours down a day, today | Hours down a day, new |
|---|---|---|---|
| 3.8 million | 3.9% | 2.2 | 1.3 |
