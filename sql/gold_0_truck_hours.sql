-- One row for every truck and hour. A line in dispatch lasts until the truck's next line.
with d as (select *, coalesce(lead(from_time) over (partition by truck_id order by from_time), timestamp '2026-12-01') as until_time from dispatch)
select truck_id, unnest(generate_series(from_time, until_time - interval 1 hour, interval 1 hour)) as hour, status from d
