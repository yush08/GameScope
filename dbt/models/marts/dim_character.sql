select character_id, character, arrived_at from {{ ref('tekken_character') }}
