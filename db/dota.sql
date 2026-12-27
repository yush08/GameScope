-- Dota 2 matches. loaders/dota_matches.py runs this itself.
CREATE TABLE IF NOT EXISTS raw.dota_match (
    match_id      bigint      PRIMARY KEY,
    started_at    timestamptz NOT NULL,
    duration      integer     NOT NULL,  -- seconds
    radiant_win   boolean     NOT NULL,
    game_mode     smallint    NOT NULL,  -- 23 is Turbo
    lobby_type    smallint    NOT NULL,  -- 7 is ranked
    avg_rank_tier smallint,              -- tens digit is the medal
    num_rank_tier smallint,              -- players whose rank is known
    cluster       smallint,
    radiant_team  smallint[]  NOT NULL,  -- hero IDs; 0 where a pick is missing
    dire_team     smallint[]  NOT NULL,
    ingested_at   timestamptz NOT NULL DEFAULT now()
);

-- One row per page fetched, so a stopped download can carry on.
CREATE TABLE IF NOT EXISTS raw.dota_page (
    below_match_id bigint      PRIMARY KEY,
    matches        integer     NOT NULL,
    ingested_at    timestamptz NOT NULL DEFAULT now()
);
