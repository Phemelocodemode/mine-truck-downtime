-- While a truck is over the limit, the alarm goes off at most once every four days. It is right if the part fails within four
-- days, and useful if there are at least eight hours left to act.
with x as (
    select r.truck_id, r.part, u.rule, l.degrees, list(epoch(r.read_at)::bigint // 3600 order by r.read_at) as hot from readings r
    cross join lateral (select unnest(['Fixed limit', 'Against the other trucks']) as rule, unnest([r.above_normal, r.above_fleet]) as over_by) u
    cross join (select unnest([4, 6, 8, 10, 12, 14, 15, 16]) as degrees) l where u.over_by > l.degrees group by all
),
a as (
    select truck_id, part, rule, degrees, to_timestamp(unnest(list_reduce(list_transform(hot, lambda h: [h]), lambda kept, h: if(h[1] - kept[-1] >= 96, list_concat(kept, h), kept))) * 3600) at time zone 'UTC' as read_at from x
),
b as (
    select a.*, (select min(j.opened) from jobs j where j.broke and j.truck_id = a.truck_id and j.part = a.part and j.opened > a.read_at and j.opened <= a.read_at + interval 96 hour) as failed from a
),
s as (select rule, degrees, part, if(read_at < timestamp '2025-12-01', 1, 2) as year, count(*) as alarms, count(*) filter (failed is null) as false_alarms,
    count(distinct (truck_id, failed)) filter (failed - read_at >= interval 8 hour) as caught, median(date_diff('hour', read_at, failed)) filter (failed - read_at >= interval 8 hour) as hours_ahead from b group by all),
n as (select part, if(opened < timestamp '2025-12-01', 1, 2) as year, count(*) as breakdowns from jobs where broke and part in ('Brake pump', 'Turbo') group by all),
every as (select n.*, rule, degrees from n cross join (select distinct rule from s) cross join (select distinct degrees from s))
select e.rule, e.degrees::int as degrees, e.part, e.year::int as year, e.breakdowns::int as breakdowns, coalesce(s.caught, 0)::int as caught, coalesce(s.alarms, 0)::int as alarms, coalesce(s.false_alarms, 0)::int as false_alarms, s.hours_ahead
from every e left join s using (rule, degrees, part, year)
