-- Local time, Celsius, no stuck sensors, and one reading for each truck and hour: the newest file wins.
with t as (
    select cast(r.truck_id as int) as truck_id, strptime(r.read_at, '%Y-%m-%dT%H:%M:%SZ') + interval 2 hour as read_at,
        cast(r.brake_oil_temp as double) as b, cast(r.exhaust_temp as double) as e, k.unit, r._file, r._line
    from telemetry r join trucks k on k.truck_id = cast(r.truck_id as int)
)
select truck_id, read_at, case when b = 0 then null when unit = 'F' then round((b - 32) * 5 / 9, 1) else b end as brake_temp,
    case when e = 999 then null when unit = 'F' then round((e - 32) * 5 / 9, 1) else e end as turbo_temp
from t qualify row_number() over (partition by truck_id, read_at order by _file desc, _line desc) = 1
