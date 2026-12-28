select 'players' as problem, app_id::text as key from {{ ref('fct_players_daily') }}
where not (low_players <= avg_players and avg_players <= peak_players)
    or low_players < 0 or snapshots > 24 or days_since_patch < 0
union all
select 'reviews', app_id::text from {{ ref('fct_reviews_daily') }}
where share_positive not between 0 and 1 or positive_reviews > reviews
    or copied_reviews > reviews or copied_positive_reviews > copied_reviews
union all
select 'price', app_id::text from {{ ref('stg_steam_prices') }}
where price > full_price or discount_pct not between 0 and 100
union all
select 'dota hero', hero from {{ ref('stg_dota_hero_daily') }} where wins > picks or picks < 0
