select 'fct_players_daily' as model, app_id, date_day
from {{ ref('fct_players_daily') }} group by app_id, date_day having count(*) > 1
union all
select 'fct_reviews_daily', app_id, date_day
from {{ ref('fct_reviews_daily') }} group by app_id, date_day having count(*) > 1
