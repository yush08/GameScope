{{ patch_impact(
    game='Dota 2',
    records=ref('int_dota_match_week'),
    characters="select hero_id as character_id, hero as character from " ~ ref('dim_hero'),
    offset_weeks=-1,
    weeks=1
) }}
