-- Every labelled character must match a real one, or its patch would silently look untouched.
select 'unknown character' as problem, label.character
from {{ ref('patch_change') }} as label
left join {{ ref('dim_character') }} as own using (character)
where label.game = 'Tekken 8' and own.character_id is null
union all
select 'unknown hero', label.character
from {{ ref('patch_change') }} as label
left join {{ ref('dim_hero') }} as own on own.hero = label.character
where label.game = 'Dota 2' and own.hero_id is null
union all
select 'impossible number', character
from (
    select character, win_rate_before, win_rate_after, effect_low, effect_high
    from {{ ref('mart_patch_impact') }}
    union all
    select character, win_rate_before, win_rate_after, effect_low, effect_high
    from {{ ref('mart_dota_patch_impact') }}
) as impact
where win_rate_before not between 0 and 1 or win_rate_after not between 0 and 1
    or effect_low > effect_high
