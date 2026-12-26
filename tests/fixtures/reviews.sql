-- Made-up reviews, enough to build and test every table on GitHub. Never load into a real database.
INSERT INTO raw.steam_review (
    recommendation_id, app_id, created_at, updated_at, voted_up,
    playtime_at_review, language, review_text, refunded, raw
)
SELECT
    game.app_id * 10000::bigint + n,
    game.app_id,
    game.released + n * interval '3 hours',
    game.released + n * interval '3 hours',
    n % 3 <> 0,
    n * 7,
    CASE WHEN n % 2 = 0 THEN 'english' ELSE 'japanese' END,
    'Sample review ' || n,
    n % 50 = 0,
    '{"steam_purchase": true, "received_for_free": false}'
FROM (
    VALUES
        (1971870, timestamptz '2023-09-19 00:00+00'),
        (1778820, timestamptz '2024-01-25 00:00+00'),
        (2767030, timestamptz '2024-12-05 00:00+00'),
        (3564740, timestamptz '2025-11-14 00:00+00')
) AS game (app_id, released)
CROSS JOIN generate_series(1, 400) AS n;
