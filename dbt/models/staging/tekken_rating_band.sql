-- Rating cut points that split each region's matches into fifths, set separately for the 14 days
-- either side of each labelled patch. Ratings can't be compared between regions, and they drift.
{{ config(materialized='table') }}
with ratings as (
    select patch.version, match.region, match.rating, count(*) as n
    from {{ ref('int_tekken_patch_window') }} as patch
    inner join {{ ref('stg_tekken_player_match') }} as match
        on match.battle_at >= patch.starts_at and match.battle_at < patch.ends_at
    where match.rating is not null
    group by 1, 2, 3
),

-- Counting each rating first is far quicker than sorting every match.
ranked as (
    select version, region, rating,
        sum(n) over (partition by version, region order by rating)
        / sum(n) over (partition by version, region) as share
    from ratings
)

select
    version,
    region,
    array[
        min(rating) filter (where share >= 0.2),
        min(rating) filter (where share >= 0.4),
        min(rating) filter (where share >= 0.6),
        min(rating) filter (where share >= 0.8)
    ] as cuts
from ranked
group by 1, 2
