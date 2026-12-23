-- What each truck did each month, in hours, with the tonnes it moved.
with h as (select truck_id, date_trunc('month', hour)::date as month, status, count(*) as hours from truck_hours group by all),
t as (select truck_id, date_trunc('month', from_time)::date as month, sum(tonnes) as tonnes from dispatch group by all)
select h.month, h.truck_id, k.model, h.status, h.hours::int as hours, case when h.status = 'Hauling' then t.tonnes else 0 end::double as tonnes
from h join trucks k using (truck_id) join t using (truck_id, month)
