-- The four weeks analysed around each labelled patch. A table, so that the limits are worked out
-- once and not again for each of the millions of matches compared with them.
{{ config(materialized='table') }}
select
    version,
    released_at - interval '14 days' as starts_at,
    released_at - interval '7 days' as week_before_at,
    released_at,
    released_at + interval '7 days' as week_after_at,
    released_at + interval '14 days' as ends_at
from {{ ref('patch') }}
where game = 'Tekken 8'
    and version in (select version from {{ ref('patch_change') }} where game = 'Tekken 8')
