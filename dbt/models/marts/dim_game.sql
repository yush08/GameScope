select
    app_id,
    game,
    released_on,
    business_model,
    patch_analysis
from {{ ref('game') }}
