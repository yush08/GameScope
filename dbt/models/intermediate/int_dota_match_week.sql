-- One row per hero per sampled match, in the four weeks around each labelled Dota 2 patch, in the
-- same shape as int_tekken_player_week. Players are not named in the source, so each match stands
-- in for one. All Pick only, ranked or not: Turbo, Ability Draft and bot matches play differently.
{{ config(materialized='table') }}
select
    patch.version,
    side.hero_id as character_id,
    greatest(match.avg_rank_tier / 10, 2) as band,  -- medal, with the few Heralds put in Guardian
    match.match_id as player,
    case
        when match.started_at < patch.released_at - interval '7 days' then -2
        when match.started_at < patch.released_at then -1
        when match.started_at < patch.released_at + interval '7 days' then 0
        else 1
    end as week,
    1 as games,
    side.won::integer as wins
from {{ ref('patch') }} as patch
inner join {{ source('raw', 'dota_match') }} as match
    on match.started_at >= patch.released_at - interval '14 days'
    and match.started_at < patch.released_at + interval '14 days'
cross join lateral (
    select unnest(match.radiant_team) as hero_id, match.radiant_win as won
    union all
    select unnest(match.dire_team), not match.radiant_win
) as side
where patch.game = 'Dota 2'
    and patch.version in (select version from {{ ref('patch_change') }} where game = 'Dota 2')
    and match.game_mode = 22
    and match.avg_rank_tier is not null
    and side.hero_id <> 0
