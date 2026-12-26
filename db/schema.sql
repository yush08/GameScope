-- Run by db/setup.py as the gamescope user. Safe to rerun; never drops anything.
\set ON_ERROR_STOP on
SET client_min_messages = warning;

CREATE SCHEMA IF NOT EXISTS raw;      -- as loaded from each source
CREATE SCHEMA IF NOT EXISTS staging;  -- cleaned and typed, built by dbt
CREATE SCHEMA IF NOT EXISTS marts;    -- what the dashboard and AI analyst read, built by dbt

-- The reader sees marts only, including tables dbt creates later.
GRANT USAGE ON SCHEMA marts TO gamescope_reader;
GRANT SELECT ON ALL TABLES IN SCHEMA marts TO gamescope_reader;
ALTER DEFAULT PRIVILEGES IN SCHEMA marts GRANT SELECT ON TABLES TO gamescope_reader;

CREATE TABLE IF NOT EXISTS raw.steam_player_snapshot (
    app_id        integer     NOT NULL,
    captured_hour timestamptz NOT NULL,
    captured_at   timestamptz NOT NULL,
    player_count  integer     NOT NULL,
    ingested_at   timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (app_id, captured_hour)
);

CREATE TABLE IF NOT EXISTS raw.steam_review (
    recommendation_id  bigint      PRIMARY KEY,
    app_id             integer     NOT NULL,
    created_at         timestamptz NOT NULL,
    updated_at         timestamptz NOT NULL,
    voted_up           boolean     NOT NULL,
    playtime_at_review integer,  -- minutes
    language           text        NOT NULL,
    review_text        text        NOT NULL,
    refunded           boolean,
    raw                jsonb       NOT NULL,  -- other fields, without the author's Steam ID
    ingested_at        timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS steam_review_app_created ON raw.steam_review (app_id, created_at);

-- Progress of the full review download, one row per game and date range.
CREATE TABLE IF NOT EXISTS raw.steam_review_backfill (
    app_id      integer     NOT NULL,
    range_start timestamptz NOT NULL,
    range_end   timestamptz NOT NULL,  -- exclusive
    cursor      text        NOT NULL DEFAULT '*',
    seen        integer     NOT NULL DEFAULT 0,
    expected    integer,               -- Steam's own count for the range
    finished_at timestamptz,
    PRIMARY KEY (app_id, range_start)
);

CREATE TABLE IF NOT EXISTS raw.steam_app_snapshot (
    app_id       integer     NOT NULL,
    captured_on  date        NOT NULL,
    currency     text,       -- null for free games
    price_cents  integer,
    discount_pct integer,
    raw          jsonb       NOT NULL,
    ingested_at  timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (app_id, captured_on)
);

CREATE TABLE IF NOT EXISTS raw.dota_hero_snapshot (
    hero_id     integer     NOT NULL,
    captured_on date        NOT NULL,
    captured_at timestamptz NOT NULL,
    hero        text        NOT NULL,
    stats       jsonb       NOT NULL,  -- the pick and win columns from data/dota_heroes
    ingested_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (hero_id, captured_on)
);

-- Sampled ranked matches from Wavu Wank. Players are one-way codes, not names or account IDs.
CREATE TABLE IF NOT EXISTS raw.tekken_replay (
    battle_at    timestamptz NOT NULL,
    p1_player    bigint      NOT NULL,
    p2_player    bigint      NOT NULL,
    game_version integer     NOT NULL,
    battle_type  smallint    NOT NULL,
    winner       smallint    NOT NULL,  -- 1 or 2
    p1_character smallint    NOT NULL,
    p2_character smallint    NOT NULL,
    p1_rating    smallint,              -- before the match
    p2_rating    smallint,
    p1_rank      smallint,
    p2_rank      smallint,
    p1_region    smallint,
    p2_region    smallint,
    ingested_at  timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (battle_at, p1_player, p2_player)
);

-- One row per 700-second window fetched, so a stopped download can carry on.
CREATE TABLE IF NOT EXISTS raw.tekken_window (
    window_end  timestamptz PRIMARY KEY,
    replays     integer     NOT NULL,
    ingested_at timestamptz NOT NULL DEFAULT now()
);
