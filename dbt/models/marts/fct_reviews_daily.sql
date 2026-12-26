select
    review.app_id,
    review.created_on as date_day,
    count(*)::integer as reviews,
    count(*) filter (where review.voted_up)::integer as positive_reviews,
    round(avg(review.voted_up::integer), 4) as share_positive,
    round(percentile_cont(0.5) within group (order by review.playtime_hours)::numeric, 1)
        as median_playtime_hours,
    count(*) filter (where review.refunded)::integer as refunded_reviews,
    review.created_on - game.released_on as days_since_launch
from {{ ref('stg_steam_reviews') }} as review
inner join {{ ref('dim_game') }} as game using (app_id)
group by review.app_id, review.created_on, game.released_on
