select
    band.version,
    match.character_id,
    (match.battle_at at time zone 'UTC')::date as date_day,
    width_bucket(match.rating, band.cuts) + 1 as rating_band,
    count(*)::integer as games,
    count(*) filter (where match.won)::integer as wins,
    round(avg(match.won::integer), 4) as win_rate
from {{ ref('patch') }} as patch
inner join {{ ref('stg_tekken_player_match') }} as match
    on match.battle_at >= patch.released_at - interval '14 days'
    and match.battle_at < patch.released_at + interval '14 days'
inner join {{ ref('tekken_rating_band') }} as band
    on band.version = patch.version and band.region = match.region
where patch.game = 'Tekken 8'
group by 1, 2, 3, 4
