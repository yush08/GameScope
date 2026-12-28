{{ config(materialized='table') }}
-- One vote per review, marking copied text: the same words posted 50 or more times in one UTC day.
-- Dota 2 has tens of thousands of these, almost all "The Best Game". Capitals and punctuation are
-- ignored, and reviews with no letters or digits are never marked. Any cutoff from 10 to 100 gives
-- every patch the same verdict.
with worded as (
    select
        app_id,
        created_at,
        created_on,
        voted_up,
        trim(lower(regexp_replace(review_text, '[^[:alnum:][:space:]]', '', 'g'))) as words
    from {{ ref('stg_steam_reviews') }}
)

select
    app_id,
    created_at,
    created_on,
    voted_up,
    words <> '' and count(*) over (partition by app_id, created_on, md5(words)) >= 50 as is_copied
from worded
