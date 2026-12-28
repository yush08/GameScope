-- How the share of positive Steam reviews changed around each patch of a game with saved reviews.
-- Copied text is left out (see int_steam_review_votes).
-- Reviews come in waves, so a textbook margin of error is far too narrow. Each change is judged
-- against ordinary dates instead: the same comparison on every date with no patch within 14 days.
with patch as (
    select game.app_id, patch.game, patch.version, patch.released_at
    from {{ ref('patch') }} as patch
    inner join {{ ref('dim_game') }} as game using (game)
    where game.app_id in (select app_id from {{ ref('fct_reviews_daily') }})
),

around as (
    select
        patch.app_id,
        patch.game,
        patch.version,
        patch.released_at,
        count(*) filter (where review.created_at < patch.released_at)::integer as reviews_before,
        count(*) filter (where review.created_at >= patch.released_at)::integer as reviews_after,
        avg(review.voted_up::integer) filter (where review.created_at < patch.released_at)
            as share_before,
        avg(review.voted_up::integer) filter (where review.created_at >= patch.released_at)
            as share_after
    from patch
    inner join {{ ref('int_steam_review_votes') }} as review
        on review.app_id = patch.app_id
        and not review.is_copied
        and review.created_at >= patch.released_at - interval '14 days'
        and review.created_at < patch.released_at + interval '14 days'
    -- Skip patches whose two weeks after are not all downloaded yet.
    where patch.released_at + interval '14 days'
        <= (select max(latest.created_at) from {{ ref('int_steam_review_votes') }} as latest
            where latest.app_id = patch.app_id)
    group by patch.app_id, patch.game, patch.version, patch.released_at
),

daily as (
    select
        app_id,
        date_day,
        reviews - copied_reviews as reviews,
        positive_reviews - copied_positive_reviews as positive_reviews
    from {{ ref('fct_reviews_daily') }}
),

ordinary as (
    select
        day.app_id,
        day.date_day,
        abs(
            sum(near.positive_reviews) filter (where near.date_day >= day.date_day)::numeric
            / sum(near.reviews) filter (where near.date_day >= day.date_day)
            - sum(near.positive_reviews) filter (where near.date_day < day.date_day)::numeric
            / sum(near.reviews) filter (where near.date_day < day.date_day)
        ) as change
    from daily as day
    inner join daily as near
        on near.app_id = day.app_id
        and near.date_day between day.date_day - 14 and day.date_day + 13
    where day.app_id in (select app_id from patch)
        and not exists (
            select 1 from patch
            where patch.app_id = day.app_id
                and abs((patch.released_at at time zone 'UTC')::date - day.date_day) < 14
        )
    group by day.app_id, day.date_day
    having count(*) = 28
),

usual as (
    select
        app_id,
        count(*)::integer as ordinary_dates,
        percentile_cont(0.5) within group (order by change)::numeric as typical_change,
        percentile_cont(0.95) within group (order by change)::numeric as usual_limit
    from ordinary
    group by app_id
)

select
    around.app_id,
    around.version,
    around.released_at,
    around.reviews_before,
    around.reviews_after,
    round(around.share_before, 4) as share_before,
    round(around.share_after, 4) as share_after,
    round(around.share_after - around.share_before, 4) as change,
    round(usual.typical_change, 4) as typical_change,
    round(usual.usual_limit, 4) as usual_limit,
    usual.ordinary_dates,
    case
        when around.share_after - around.share_before > usual.usual_limit then 'unusual rise'
        when around.share_before - around.share_after > usual.usual_limit then 'unusual fall'
        else 'usual range'
    end as verdict,
    (
        select string_agg(other.version, ', ' order by other.released_at)
        from patch as other
        where other.app_id = around.app_id
            and other.version <> around.version
            and other.released_at > around.released_at - interval '14 days'
            and other.released_at < around.released_at + interval '14 days'
    ) as other_patches
from around
inner join usual using (app_id)
