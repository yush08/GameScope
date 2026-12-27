{{ patch_impact(
    game='Tekken 8',
    records=ref('int_tekken_player_week'),
    characters="select character_id, character from " ~ ref('dim_character'),
    offset_weeks=-1,
    weeks=1
) }}
