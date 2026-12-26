{# One row per patch: did buffed characters rise and nerfed ones fall, on average?
   `impact` is a table made by tekken_patch_impact. The rule was fixed before the results were seen. #}
{% macro tekken_patch_verdict(impact) %}
with characters as (
    select *,
        case change_type when 'buff' then 1 when 'nerf' then -1 end as direction
    from {{ impact }}
),

untouched as (
    select version, count(*) as n, avg(change) as mean_change,
        greatest(stddev_samp(change), sqrt(avg(std_error ^ 2))) as spread
    from characters
    where change_type = 'none'
    group by 1
),

targeted as (
    select version,
        count(*) as k,
        count(*) filter (where direction = 1) as buffs,
        count(*) filter (where direction = -1) as nerfs,
        count(*) filter (where direction * effect > 0) as moved_as_intended,
        count(*) filter (where direction = 1 and effect_low > 0 or direction = -1 and effect_high < 0)
            as clearly_as_intended,
        count(*) filter (where direction = 1 and effect_high < 0 or direction = -1 and effect_low > 0)
            as clearly_opposite,
        avg(direction * change) as mean_directed,
        avg(direction) as mean_direction
    from characters
    where direction is not null
    group by 1
),

-- How far apart the characters' win rates were, which a good balance patch should shrink.
balance as (
    select version, stddev_samp(win_rate_before) as spread_before,
        stddev_samp(win_rate_after) as spread_after
    from characters
    group by 1
),

estimate as (
    select *,
        mean_directed - mean_direction * mean_change as intended_effect,
        spread * sqrt(1.0 / k + mean_direction ^ 2 / n)
        * (1.95996 + 2.37227 / (n - 1) + 2.8225 / (n - 1) ^ 2 + 2.5559 / (n - 1) ^ 3) as margin
    from targeted
    inner join untouched using (version)
    inner join balance using (version)
)

select
    version,
    buffs,
    nerfs,
    n as untouched_characters,
    moved_as_intended,
    clearly_as_intended,
    clearly_opposite,
    round(intended_effect::numeric, 4) as intended_effect,
    round((intended_effect - margin)::numeric, 4) as effect_low,
    round((intended_effect + margin)::numeric, 4) as effect_high,
    case
        when intended_effect - margin > 0 then 'worked'
        when intended_effect + margin < 0 then 'backfired'
        else 'no clear effect'
    end as verdict,
    round(spread_before::numeric, 4) as win_rate_spread_before,
    round(spread_after::numeric, 4) as win_rate_spread_after
from estimate
{% endmacro %}
