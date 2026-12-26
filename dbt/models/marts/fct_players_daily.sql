with daily as (
    select
        app_id,
        captured_on as date_day,
        round(avg(player_count))::integer as avg_players,
        max(player_count) as peak_players,
        min(player_count) as low_players,
        count(*)::integer as snapshots
    from {{ ref('stg_steam_players') }}
    group by app_id, captured_on
)

select
    daily.*,
    -- Average, peak and low mislead when the missing hours were busy or quiet ones.
    daily.snapshots >= 20 as is_reliable,
    daily.date_day - game.released_on as days_since_launch,
    daily.date_day - (
        select max((patch.released_at at time zone 'UTC')::date)
        from {{ ref('patch') }} as patch
        where patch.game = game.game
            and (patch.released_at at time zone 'UTC')::date <= daily.date_day
    ) as days_since_patch  -- null until a game's patches are listed in the patch seed
from daily
inner join {{ ref('dim_game') }} as game using (app_id)
