select
    app_id,
    captured_on,
    currency,
    round((raw ->> 'full_price_cents')::integer / 100.0, 2) as full_price,
    round(price_cents / 100.0, 2) as price,
    discount_pct
from {{ source('raw', 'steam_app_snapshot') }}
