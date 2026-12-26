-- Two rows per match, one for each player. Draws and mirror matches say nothing about a
-- character's strength, so they are left out.
select
    match.battle_at,
    side.player,
    side.character_id,
    side.opponent_id,
    side.rating,
    coalesce(side.region, 0) as region,
    side.won
from {{ source('raw', 'tekken_replay') }} as match
cross join lateral (
    values
        (p1_player, p1_character, p2_character, p1_rating, p1_region, winner = 1),
        (p2_player, p2_character, p1_character, p2_rating, p2_region, winner = 2)
) as side (player, character_id, opponent_id, rating, region, won)
where match.winner in (1, 2)
    and match.p1_character <> match.p2_character
