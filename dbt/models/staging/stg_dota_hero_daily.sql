-- Each snapshot holds the last 7 days. Day 0 was still in progress, so only days 1 to 6 count.
-- Snapshots overlap; the newest one wins.
select distinct on (hero_id, played_on)
    s.hero_id,
    s.hero,
    s.captured_on - d.days_ago as played_on,
    (s.stats ->> format('pub_pick_%sd', d.days_ago))::integer as picks,
    (s.stats ->> format('pub_win_%sd', d.days_ago))::integer as wins
from {{ source('raw', 'dota_hero_snapshot') }} as s
cross join generate_series(1, 6) as d (days_ago)
order by hero_id, played_on, s.captured_on desc
