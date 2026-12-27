-- Each player's record with each character in the four weeks around a labelled patch. `week` is -2
-- or -1 before the patch, 0 or 1 after. Scanning the matches is slow, so both the patch impact
-- and its fake-date check start from this table.
{{ config(materialized='table') }}
select
    patch.version,
    match.character_id,
    width_bucket(match.rating, band.cuts) as band,
    match.player,
    case
        when match.battle_at < patch.week_before_at then -2
        when match.battle_at < patch.released_at then -1
        when match.battle_at < patch.week_after_at then 0
        else 1
    end as week,
    count(*)::integer as games,
    count(*) filter (where match.won)::integer as wins
from {{ ref('int_tekken_patch_window') }} as patch
inner join {{ ref('stg_tekken_player_match') }} as match
    on match.battle_at >= patch.starts_at and match.battle_at < patch.ends_at
inner join {{ ref('tekken_rating_band') }} as band
    on band.version = patch.version and band.region = match.region
inner join {{ ref('dim_character') }} as own on own.character_id = match.character_id
inner join {{ ref('dim_character') }} as opponent on opponent.character_id = match.opponent_id
-- New characters have no "before", and change who everyone else meets.
where coalesce(own.arrived_at, '-infinity') < patch.starts_at
    and coalesce(opponent.arrived_at, '-infinity') < patch.starts_at
group by 1, 2, 3, 4, 5
