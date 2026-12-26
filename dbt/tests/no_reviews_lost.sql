-- Every review saved must reach the daily table, and finished downloads must match Steam's count.
-- Steam's count can drift by a few as reviews are deleted, so allow 0.5%.
select 'mart' as problem, saved.n as expected, mart.n as actual
from (select count(*) as n from {{ source('raw', 'steam_review') }}) as saved
cross join (select coalesce(sum(reviews), 0) as n from {{ ref('fct_reviews_daily') }}) as mart
where saved.n <> mart.n
union all
select 'download ' || app_id, sum(expected), sum(seen)
from {{ source('raw', 'steam_review_backfill') }}
where finished_at is not null
group by app_id
having abs(sum(expected) - sum(seen)) > 0.005 * sum(expected)
