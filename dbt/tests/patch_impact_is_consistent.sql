-- Every labelled character must match a real one, or its patch would silently look untouched.
select 'unknown character' as problem, label.character
from {{ ref('patch_change') }} as label
left join {{ ref('dim_character') }} as own using (character)
where label.game = 'Tekken 8' and own.character_id is null
union all
select 'impossible number', character
from {{ ref('mart_patch_impact') }}
where win_rate_before not between 0 and 1 or win_rate_after not between 0 and 1
    or effect_low > effect_high
