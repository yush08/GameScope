select
    app_id,
    captured_hour,
    (captured_hour at time zone 'UTC')::date as captured_on,
    player_count
from {{ source('raw', 'steam_player_snapshot') }}
