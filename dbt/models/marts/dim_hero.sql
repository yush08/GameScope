select distinct on (hero_id) hero_id, hero
from {{ source('raw', 'dota_hero_snapshot') }}
order by hero_id, captured_on desc
