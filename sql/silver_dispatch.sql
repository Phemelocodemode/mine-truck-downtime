-- "HT-07", "ht7" and "HT 07" are one truck.
select distinct cast(regexp_extract(truck, '(\d+)', 1) as int) as truck_id, strptime(from_time, '%Y/%m/%d %H:%M') as from_time,
    case status when 'HAUL' then 'Hauling' when 'QUEUE' then 'Queueing' when 'SHIFT' then 'Shift change' when 'SVC' then 'Service'
        when 'RAIN' then 'Rain' when 'BD' then 'Breakdown' when 'PM' then 'Planned swap' end as status,
    cast(loads as int) as loads, cast(tonnes as int) as tonnes
from dispatch
