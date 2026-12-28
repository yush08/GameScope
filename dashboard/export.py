"""Save the results the dashboard and the website show, as small files.

    python dashboard/export.py

Writes CSV files to dashboard/tables/ and the same results to docs/site/data.js. Both are read in
place of the database, so they can be hosted without a password.

The Dota 2 results are early, so they go only to docs/site/dota.js, which Git ignores and the
website loads only on this computer.
"""

import csv
import json
import sys
from pathlib import Path

import psycopg

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "loaders"))
from db import dsn

# Judged by hand in docs/tekken_ranking.md, from the fake-date check and what else changed.
EVIDENCE = {
    "1.04": "Strong",
    "1.09.01": "Fair",
    "2.00.02": "Weak",
    "2.03.01": "Weak",
    "7.41f": "Fair",
}

TABLES = {
    "patch_verdict": """
        SELECT verdict.version, (patch.released_at AT TIME ZONE 'UTC')::date AS released_on, verdict.buffs, verdict.nerfs,
            verdict.untouched_characters, verdict.moved_as_intended, verdict.intended_effect,
            verdict.effect_low, verdict.effect_high, verdict.verdict,
            fake.intended_effect AS fake_date_effect
        FROM marts.mart_patch_verdict AS verdict
        INNER JOIN marts.mart_patch_verdict_placebo AS fake USING (version)
        INNER JOIN staging.patch AS patch
            ON patch.game = 'Tekken 8' AND patch.version = verdict.version
        ORDER BY verdict.intended_effect DESC
    """,
    "patch_impact": """
        SELECT impact.version, (patch.released_at AT TIME ZONE 'UTC')::date AS released_on, impact.character,
            impact.change_type, label.summary, impact.games_before, impact.games_after,
            impact.pick_share_before, impact.pick_share_after, impact.win_rate_before,
            impact.win_rate_after, impact.effect, impact.effect_low, impact.effect_high,
            fake.effect AS drift_before
        FROM marts.mart_patch_impact AS impact
        INNER JOIN marts.mart_patch_placebo AS fake USING (version, character_id)
        INNER JOIN staging.patch AS patch
            ON patch.game = 'Tekken 8' AND patch.version = impact.version
        LEFT JOIN staging.patch_change AS label
            ON label.game = 'Tekken 8' AND label.version = impact.version
            AND label.character = impact.character
        ORDER BY patch.released_at DESC, impact.effect DESC, impact.character
    """,
    "character_daily": """
        SELECT daily.version, own.character, daily.date_day, sum(daily.games) AS games,
            sum(daily.wins) AS wins
        FROM marts.fct_character_daily AS daily
        INNER JOIN marts.dim_character AS own USING (character_id)
        INNER JOIN marts.mart_patch_impact AS impact USING (version, character_id)
        GROUP BY 1, 2, 3
        ORDER BY 1, 2, 3
    """,
    "patch_reviews": """
        SELECT game.game, review.version, (review.released_at AT TIME ZONE 'UTC')::date AS released_on,
            review.reviews_before, review.reviews_after, review.share_before, review.share_after,
            review.change, review.verdict, review.typical_change, review.usual_limit,
            review.ordinary_dates, review.other_patches
        FROM marts.mart_patch_reviews AS review
        INNER JOIN marts.dim_game AS game USING (app_id)
        ORDER BY game.game DESC, review.released_at DESC
    """,
    "reviews_weekly": """
        SELECT game.game, date_trunc('week', daily.date_day)::date AS week,
            sum(daily.reviews - daily.copied_reviews) AS reviews,
            sum(daily.positive_reviews - daily.copied_positive_reviews) AS positive_reviews
        FROM marts.fct_reviews_daily AS daily
        INNER JOIN marts.dim_game AS game USING (app_id)
        WHERE daily.app_id IN (SELECT app_id FROM marts.mart_patch_reviews)
        GROUP BY 1, 2
        ORDER BY 1 DESC, 2
    """,
}

# The same columns for Dota 2. Heroes are picked less often than Tekken characters, so their win
# rates are in two-day blocks counted from the patch, each named after the day it starts.
DOTA_TABLES = {
    name: query.replace("marts.mart_patch_", "marts.mart_dota_patch_").replace(
        "'Tekken 8'", "'Dota 2'"
    )
    for name, query in TABLES.items()
    if name in ("patch_verdict", "patch_impact")
} | {
    "fake_range": "SELECT version, effect_low, effect_high FROM marts.mart_dota_patch_verdict_placebo",
    # Counted by hero number before the names are joined: sorting every pick by name is far slower.
    "character_daily": """
        WITH match AS MATERIALIZED (
            SELECT patch.version, match.radiant_team, match.dire_team, match.radiant_win,
                (date_bin('2 days', match.started_at, patch.released_at)
                    AT TIME ZONE 'UTC')::date AS date_day
            FROM raw.dota_match AS match
            INNER JOIN staging.patch AS patch
                ON patch.game = 'Dota 2'
                AND match.started_at >= patch.released_at - interval '14 days'
                AND match.started_at < patch.released_at + interval '14 days'
            INNER JOIN marts.mart_dota_patch_verdict USING (version)
            WHERE match.game_mode = 22 AND match.avg_rank_tier IS NOT NULL
        ),
        pick AS (
            SELECT version, date_day, unnest(radiant_team) AS hero_id, radiant_win AS won FROM match
            UNION ALL
            SELECT version, date_day, unnest(dire_team), NOT radiant_win FROM match
        ),
        hero_day AS (
            SELECT version, hero_id, date_day, count(*) AS games, sum(won::integer) AS wins
            FROM pick
            GROUP BY version, hero_id, date_day
        )
        SELECT hero_day.version, own.hero AS character, hero_day.date_day, hero_day.games, hero_day.wins
        FROM hero_day
        INNER JOIN marts.dim_hero AS own USING (hero_id)
        INNER JOIN marts.mart_dota_patch_impact AS impact
            ON impact.version = hero_day.version AND impact.character_id = hero_day.hero_id
        ORDER BY 1, 2, 3
    """,
    "matches": """
        SELECT version, count(*) AS matches
        FROM (SELECT DISTINCT version, player FROM staging.int_dota_match_week) AS match
        GROUP BY version
    """,
}


def points(share: str) -> float:
    return round(float(share) * 100, 4)


def website_data(tables: dict[str, list[dict]]) -> dict:
    """Nest the three tables by patch and character, with shares turned into percentage points."""
    patches = {}
    for row in tables["patch_impact"]:
        patch = patches.setdefault(
            row["version"],
            {"version": row["version"], "released": row["released_on"], "characters": {}},
        )
        patch["characters"][row["character"]] = {
            "name": row["character"],
            "kind": row["change_type"],
            "summary": row["summary"],
            "matches": int(row["games_before"]) + int(row["games_after"]),
            "before": points(row["win_rate_before"]),
            "after": points(row["win_rate_after"]),
            "effect": points(row["effect"]),
            "low": points(row["effect_low"]),
            "high": points(row["effect_high"]),
            "drift": points(row["drift_before"]),
            "picks": points(row["pick_share_after"]),
            "picksBefore": points(row["pick_share_before"]),
            "daily": [],
        }
    for row in tables["character_daily"]:
        character = patches[row["version"]]["characters"][row["character"]]
        character["daily"].append([row["date_day"], int(row["games"]), int(row["wins"])])
    for row in tables["patch_verdict"]:
        patches[row["version"]]["verdict"] = {
            "result": row["verdict"],
            "evidence": EVIDENCE.get(row["version"]),
            "effect": points(row["intended_effect"]),
            "low": points(row["effect_low"]),
            "high": points(row["effect_high"]),
            "fake": points(row["fake_date_effect"]),
            "moved": int(row["moved_as_intended"]),
            "targeted": int(row["buffs"]) + int(row["nerfs"]),
            "untouched": int(row["untouched_characters"]),
        }
    return {
        "patches": [
            patch | {"characters": list(patch["characters"].values())} for patch in patches.values()
        ]
    }


def review_data(tables: dict[str, list[dict]]) -> list[dict]:
    """For each game, the share of positive Steam reviews around each patch and in each week."""
    games = dict.fromkeys(row["game"] for row in tables["patch_reviews"])
    return [
        game_reviews(
            game,
            *(
                [r for r in tables[t] if r["game"] == game]
                for t in ("patch_reviews", "reviews_weekly")
            ),
        )
        for game in games
    ]


def game_reviews(game: str, rows: list[dict], weeks: list[dict]) -> dict:
    return {
        "game": game,
        "typical": points(rows[0]["typical_change"]),
        "limit": points(rows[0]["usual_limit"]),
        "ordinaryDates": int(rows[0]["ordinary_dates"]),
        "patches": [
            {
                "version": row["version"],
                "released": row["released_on"],
                "before": points(row["share_before"]),
                "after": points(row["share_after"]),
                "change": points(row["change"]),
                "reviewsBefore": int(row["reviews_before"]),
                "reviewsAfter": int(row["reviews_after"]),
                "verdict": row["verdict"],
                "others": row["other_patches"],
            }
            for row in rows
        ],
        "weekly": [
            [row["week"], int(row["reviews"]), int(row["positive_reviews"])] for row in weeks
        ],
    }


def copy_csv(sql: psycopg.Cursor, query: str) -> str:
    with sql.copy(f"COPY ({query}) TO STDOUT (FORMAT csv, HEADER)") as copy:
        return b"".join(copy).decode()


def save_script(path: Path, variable: str, data: dict) -> None:
    text = json.dumps(data, separators=(",", ":"))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"window.{variable} = {text};\n", encoding="utf-8", newline="\n")
    print(f"Saved docs/site/{path.name}")


def main() -> int:
    site = HERE.parent / "docs" / "site"
    folder = HERE / "tables"
    folder.mkdir(exist_ok=True)
    with psycopg.connect(dsn()) as db, db.cursor() as sql:
        for name, query in TABLES.items():
            text = copy_csv(sql, query)
            rows = text.count("\n") - 1
            if not rows:  # a new database: keep the tables that came with the repository
                print(f"Skipped {name}: no rows yet")
                continue
            (folder / f"{name}.csv").write_text(text, encoding="utf-8", newline="\n")
            print(f"Saved dashboard/tables/{name}.csv, {rows} rows")
        dota = {
            name: list(csv.DictReader(copy_csv(sql, query).splitlines()))
            for name, query in DOTA_TABLES.items()
        }

    tables = {}
    for name in TABLES:
        with (folder / f"{name}.csv").open(encoding="utf-8", newline="") as file:
            tables[name] = list(csv.DictReader(file))
    save_script(
        site / "data.js", "GAMESCOPE", website_data(tables) | {"reviews": review_data(tables)}
    )
    if dota["matches"]:
        data = website_data(dota)
        counts = {row["version"]: int(row["matches"]) for row in dota["matches"]}
        for patch in data["patches"]:
            patch["matches"] = counts[patch["version"]]
        for row in dota["fake_range"]:
            verdict = next(p for p in data["patches"] if p["version"] == row["version"])["verdict"]
            verdict["fakeLow"] = points(row["effect_low"])
            verdict["fakeHigh"] = points(row["effect_high"])
        save_script(site / "dota.js", "GAMESCOPE_DOTA", data)
    return 0


if __name__ == "__main__":
    sys.exit(main())
