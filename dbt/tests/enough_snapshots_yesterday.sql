-- Warns, rather than fails: missed hours can't be fixed, but should be noticed.
{{ config(severity='warn') }}
select game.game, coalesce(players.snapshots, 0) as snapshots
from {{ ref('dim_game') }} as game
left join {{ ref('fct_players_daily') }} as players
    on players.app_id = game.app_id
    and players.date_day = (now() at time zone 'UTC')::date - 1
where coalesce(players.snapshots, 0) < 20
