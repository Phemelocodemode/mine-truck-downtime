-- One brake pump, from five days before it broke: the truck next to the other trucks in the same hours.
with j as (select job_no, truck_id, part, opened from jobs where broke and part = 'Brake pump'),
r as (select j.job_no, j.truck_id, date_diff('hour', j.opened, r.read_at)::int as hours_to_go, r.temp, r.fleet, r.above_fleet
    from j join readings r on r.truck_id = j.truck_id and r.part = j.part and r.read_at < j.opened and r.read_at >= j.opened - interval 120 hour),
pick as (select job_no from r group by job_no having count(*) >= 70 and avg(above_fleet) filter (hours_to_go < -80) < 2 and min(hours_to_go) filter (above_fleet > 7) between -55 and -38 order by job_no limit 1)
select truck_id, (floor(hours_to_go / 4.0) * 4)::int as hours_to_go, avg(temp) as this_truck, avg(fleet) as other_trucks from r join pick using (job_no) group by all
