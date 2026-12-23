select date_trunc('month', j.opened)::date as month, j.truck_id, k.model, j.part, count(*)::int as breakdowns,
    sum(date_diff('hour', j.opened, least(j.closed, timestamp '2026-12-01')))::double as hours
from jobs j join trucks k using (truck_id) where j.broke group by all
