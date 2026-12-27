"""Save the tables the dashboard shows as small CSV files in dashboard/tables/.

    python dashboard/export.py

The dashboard reads these files and not the database, so it can be hosted without a password.
"""

import sys
from pathlib import Path

import psycopg

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "loaders"))
from db import dsn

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
}


def main() -> int:
    folder = HERE / "tables"
    folder.mkdir(exist_ok=True)
    with psycopg.connect(dsn()) as db, db.cursor() as sql:
        for name, query in TABLES.items():
            with sql.copy(f"COPY ({query}) TO STDOUT (FORMAT csv, HEADER)") as copy:
                text = b"".join(copy).decode()
            rows = text.count("\n") - 1
            if not rows:  # a new database: keep the tables that came with the repository
                print(f"Skipped {name}: no rows yet")
                continue
            (folder / f"{name}.csv").write_text(text, encoding="utf-8", newline="\n")
            print(f"Saved dashboard/tables/{name}.csv, {rows} rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
