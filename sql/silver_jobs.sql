select cast(job_no as int) as job_no, cast(regexp_extract(truck, '(\d+)', 1) as int) as truck_id,
    case when part ilike 'br%' then 'Brake pump' when part ilike 'turbo%' then 'Turbo' when part ilike 't_re%' then 'Tyres' when part ilike 'elec%' or part = 'wiring' then 'Electrical' end as part,
    strptime(opened, '%d-%b-%Y %H:%M') as opened, strptime(closed, '%d-%b-%Y %H:%M') as closed, job_type = 'BD' as broke
from workshop
