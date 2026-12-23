-- Two ways to look at a temperature, over the last six hauling hours: how far above normal for the part (fixed limit), and
-- how far above the other trucks in the same hour. The count starts again after a repair.
with r as (
    select t.truck_id, t.read_at, unnest(['Brake pump', 'Turbo']) as part, unnest([t.brake_temp, t.turbo_temp]) as temp
    from telemetry t join truck_hours h on h.truck_id = t.truck_id and h.hour = t.read_at and h.status = 'Hauling'
),
f as (select *, median(temp) over (partition by part, read_at) as fleet, median(temp) over (partition by part) as normal from r where temp is not null),
l as (select f.*, j.opened as repaired from f asof left join (select truck_id, part, opened from jobs) j on j.truck_id = f.truck_id and j.part = f.part and j.opened <= f.read_at)
select truck_id, part, read_at, temp, fleet,
    case when count(*) over w = 6 then avg(temp - normal) over w end as above_normal, case when count(*) over w = 6 then avg(temp - fleet) over w end as above_fleet
from l window w as (partition by truck_id, part, repaired order by read_at rows between 5 preceding and current row)
