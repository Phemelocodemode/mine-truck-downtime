-- Where do the 24 hours go? | What the truck does | Hours a day
select status, format('{:.1f}', sum(hours) / (select sum(hours) from hours) * 24) from hours group by 1 order by sum(hours) desc;

-- What breaks? | Part | Breakdowns in two years | Hours down | Share of hours down
select part, sum(breakdowns)::int, format('{:,.0f}', sum(hours)), format('{:.0f}%', 100 * sum(hours) / sum(sum(hours)) over ()) from breakdowns group by 1 order by sum(hours) desc;

-- Can we see it coming? | Alarm | Degrees above | Breakdowns caught | False alarms a month | Hours of warning
select rule, degrees, format('{:.0f}%', 100.0 * sum(caught) / sum(breakdowns)), format('{:.1f}', sum(false_alarms) / 24.0), format('{:.0f}', avg(hours_ahead)) from alarms group by rule, degrees order by rule, degrees;

-- Does the alarm hold up? The limit with the most breakdowns caught for at most five false alarms a month in year one, tested on year two | Alarm | Limit | Caught, year 1 | False alarms a month, year 1 | Caught, year 2 | False alarms a month, year 2
with y as (select rule, degrees, year, sum(caught) / sum(breakdowns) as caught, sum(false_alarms) / 12.0 as wrong from alarms group by all),
pick as (select * from y where year = 1 and wrong <= 5 qualify row_number() over (partition by rule order by caught desc) = 1)
select p.rule, p.degrees, format('{:.0f}%', 100 * p.caught), format('{:.1f}', p.wrong), format('{:.0f}%', 100 * t.caught), format('{:.1f}', t.wrong) from pick p join y t on t.rule = p.rule and t.degrees = p.degrees and t.year = 2 order by p.rule;

-- When should we swap a part? | Part | Swap at (hauling hours) | Hours down per 1,000, today | Predicted | When the trucks really drive it | Parts used in year 2, today | Parts used, new
select part, format('{:,}', swap_age), format('{:.0f}', today_real), format('{:.0f}', new_predicted), format('{:.0f}', new_real), parts_today, parts_new from replay order by today_real desc;

-- What does it bring? | Extra tonnes in a year | More | Hours down a day, today | Hours down a day, new
select format('{:.1f} million', extra_mt), format('{:.1f}%', 100 * extra_tonnes_share), format('{:.1f}', down_today), format('{:.1f}', down_new) from replay_total;
