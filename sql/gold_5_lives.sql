-- How long each part lasted in the first year, in hauling hours. Parts that were still working at the end count too, as "at least
-- this long", and so do parts that were already used on day one.
with h as (select truck_id, hour, sum((status = 'Hauling')::int) over (partition by truck_id order by hour) as hauled from truck_hours where hour < timestamp '2025-12-01'),
total as (select truck_id, max(hauled) as hauled from h group by 1),
j as (select j.truck_id, j.part, j.broke, h.hauled from jobs j join h on h.truck_id = j.truck_id and h.hour = j.opened),
starts as (select truck_id, part, hours_on_part as age_in, 0 as hauled from parts_on_day_one union all select truck_id, part, 0, hauled from j)
select s.truck_id, s.part, s.age_in::int as age_in, (s.age_in + coalesce(e.hauled, t.hauled) - s.hauled)::int as age_out, coalesce(e.broke, false) as broke
from starts s join total t using (truck_id)
left join lateral (select hauled, broke from j where j.truck_id = s.truck_id and j.part = s.part and j.hauled > s.hauled order by hauled limit 1) e on true
