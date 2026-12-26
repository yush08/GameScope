select
    day::date as date_day,
    extract(isodow from day)::integer as weekday,  -- Monday is 1
    trim(to_char(day, 'Day')) as weekday_name,
    extract(isodow from day) in (6, 7) as is_weekend,
    date_trunc('month', day)::date as month_start
from generate_series('2023-01-01'::timestamp, current_date + 60, interval '1 day') as day
