select
    recommendation_id,
    app_id,
    created_at,
    (created_at at time zone 'UTC')::date as created_on,
    updated_at,
    voted_up,
    round(playtime_at_review / 60.0, 1) as playtime_hours,
    language,
    review_text,
    coalesce(refunded, false) as refunded,
    (raw ->> 'steam_purchase')::boolean as steam_purchase,
    (raw ->> 'received_for_free')::boolean as received_for_free
from {{ source('raw', 'steam_review') }}
