-- What if we always swapped a part at a certain age? From the first year: the chance that it survives to that age (life table),
-- and the hours down for every 1,000 hours of hauling, breakdowns and planned swaps together.
with ages as (select unnest(generate_series(100, 5000, 100)) as age),
risk as (
    select l.part, a.age, sum(greatest(0, least(l.age_out, a.age) - greatest(l.age_in, a.age - 100))) as hours_at_risk, count(*) filter (l.broke and l.age_out > a.age - 100 and l.age_out <= a.age) as broke
    from lives l cross join ages a group by all
),
alive as (select *, exp(-sum(100.0 * broke / nullif(hours_at_risk, 0)) over (partition by part order by age)) as survives from risk where hours_at_risk >= 1500),
used as (select *, sum(50 * (survives + before)) over (partition by part order by age) as hours_used from (select *, coalesce(lag(survives) over (partition by part order by age), 1) as before from alive)),
down as (select part, avg(date_diff('hour', opened, closed)) as hours_down from jobs where broke and opened < timestamp '2025-12-01' group by 1),
today as (select part, 1000.0 * count(*) filter (broke) / sum(age_out - age_in) as breakdowns from lives group by 1)
select u.part, u.age::int as age, u.survives, d.hours_down, s.planned_hours::double as planned_hours, 1000 * ((1 - u.survives) * d.hours_down + u.survives * s.planned_hours) / u.hours_used as lost_per_1000,
    1000 / u.hours_used as parts_per_1000, t.breakdowns * d.hours_down as today_per_1000, t.breakdowns as today_parts_per_1000
from used u join down d using (part) join swap_times s using (part) join today t using (part)
