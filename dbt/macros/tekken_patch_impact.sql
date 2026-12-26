{# Difference-in-differences for every labelled Tekken 8 patch.
   `offset_days` moves the cutoff away from the real patch; `days` is the span either side. #}
{% macro tekken_patch_impact(offset_days, days) %}
with labelled as (
    select version, released_at + interval '{{ offset_days }} days' as cutoff
    from {{ ref('patch') }}
    where game = 'Tekken 8'
        and version in (select version from {{ ref('patch_change') }} where game = 'Tekken 8')
),

matches as (
    select
        labelled.version,
        match.character_id,
        match.player,
        width_bucket(match.rating, band.cuts) as band,
        match.battle_at >= labelled.cutoff as is_after,
        match.won
    from labelled
    inner join {{ ref('stg_tekken_player_match') }} as match
        on match.battle_at >= labelled.cutoff - interval '{{ days }} days'
        and match.battle_at < labelled.cutoff + interval '{{ days }} days'
    inner join {{ ref('tekken_rating_band') }} as band
        on band.version = labelled.version and band.region = match.region
    inner join {{ ref('dim_character') }} as own on own.character_id = match.character_id
    inner join {{ ref('dim_character') }} as opponent on opponent.character_id = match.opponent_id
    -- New characters have no "before", and change who everyone else meets.
    where coalesce(own.arrived_at, '-infinity') < labelled.cutoff - interval '{{ days }} days'
        and coalesce(opponent.arrived_at, '-infinity')
        < labelled.cutoff - interval '{{ days }} days'
),

by_player as (
    select version, character_id, band, is_after, player, count(*) as games,
        count(*) filter (where won) as wins
    from matches
    group by 1, 2, 3, 4, 5
),

by_band as (
    select version, character_id, band, is_after, sum(games) as games,
        sum(wins)::float / sum(games) as win_rate
    from by_player
    group by 1, 2, 3, 4
),

-- Each band counts equally before and after, by its share of the character's games overall.
weights as (
    select version, character_id, band,
        sum(games)::float / sum(sum(games)) over (partition by version, character_id) as weight
    from by_band
    group by 1, 2, 3
),

changes as (
    select version, character_id,
        sum(games) filter (where not is_after)::integer as games_before,
        sum(games) filter (where is_after)::integer as games_after,
        sum(weight * win_rate) filter (where not is_after) as win_rate_before,
        sum(weight * win_rate) filter (where is_after) as win_rate_after
    from by_band inner join weights using (version, character_id, band)
    group by 1, 2
),

-- One player's many matches are not independent, so sampling error is added up by player.
player_influence as (
    select p.version, p.character_id, p.player,
        sum(
            case when p.is_after then 1 else -1 end
            * w.weight * (p.wins - p.games * b.win_rate) / b.games
        ) as influence
    from by_player as p
    inner join by_band as b using (version, character_id, band, is_after)
    inner join weights as w using (version, character_id, band)
    group by 1, 2, 3
),

errors as (
    select version, character_id, sqrt(sum(influence ^ 2)) as std_error
    from player_influence
    group by 1, 2
),

pick_shares as (
    select version, character_id,
        games_before::float / sum(games_before) over (partition by version) as pick_before,
        games_after::float / sum(games_after) over (partition by version) as pick_after
    from changes
),

labels as (
    select changes.*, pick_shares.pick_before, pick_shares.pick_after, errors.std_error, own.character,
        coalesce(label.change_type, 'none') as change_type,
        win_rate_after - win_rate_before as change
    from changes
    inner join errors using (version, character_id)
    inner join pick_shares using (version, character_id)
    inner join {{ ref('dim_character') }} as own using (character_id)
    left join {{ ref('patch_change') }} as label
        on label.game = 'Tekken 8'
        and label.version = changes.version
        and label.character = own.character
),

untouched as (
    select version, avg(change) as mean_change, stddev_samp(change) as spread, count(*) as n
    from labels
    where change_type = 'none'
    group by version
),

-- 97.5% point of Student's t, by the usual series in 1/df: fewer untouched characters, wider range.
critical as (
    select version, 1.95996 + 2.37227 / (n - 1) + 2.8225 / (n - 1) ^ 2 + 2.5559 / (n - 1) ^ 3 as t
    from untouched
    where n > 2
),

effects as (
    select labels.*, untouched.spread, untouched.n, critical.t,
        -- For an untouched character, compare with the other untouched ones.
        case
            when change_type = 'none' then (change - mean_change) * n / nullif(n - 1, 0)
            else change - mean_change
        end as effect,
        -- The spread already contains a typical character's sampling error; use the larger.
        greatest(spread, std_error) * sqrt(1 + 1.0 / n) as effect_error
    from labels
    inner join untouched using (version)
    inner join critical using (version)
)

select
    version,
    character_id,
    character,
    change_type,
    n as untouched_characters,
    games_before,
    games_after,
    round(pick_before::numeric, 4) as pick_share_before,
    round(pick_after::numeric, 4) as pick_share_after,
    round(win_rate_before::numeric, 4) as win_rate_before,
    round(win_rate_after::numeric, 4) as win_rate_after,
    round(change::numeric, 4) as change,
    round(std_error::numeric, 5) as std_error,
    round(effect::numeric, 4) as effect,
    round((effect - t * effect_error)::numeric, 4) as effect_low,
    round((effect + t * effect_error)::numeric, 4) as effect_high
from effects
{% endmacro %}
