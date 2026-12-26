-- Rating cut points that split each region's matches into fifths, set separately for the 14 days
-- either side of each labelled patch. Ratings can't be compared between regions, and they drift.
{{ config(materialized='table') }}
select
    patch.version,
    match.region,
    percentile_disc(array[0.2, 0.4, 0.6, 0.8]) within group (order by match.rating) as cuts
from {{ ref('patch') }} as patch
inner join {{ ref('stg_tekken_player_match') }} as match
    on match.battle_at >= patch.released_at - interval '14 days'
    and match.battle_at < patch.released_at + interval '14 days'
where patch.game = 'Tekken 8'
    and patch.version in (select version from {{ ref('patch_change') }} where game = 'Tekken 8')
group by 1, 2
