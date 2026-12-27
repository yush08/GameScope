"""Save the results the dashboard and the website show, as small files.

    python dashboard/export.py

Writes CSV files to dashboard/tables/ and the same results to docs/site/data.js. Both are read in
place of the database, so they can be hosted without a password.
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
EVIDENCE = {"1.04": "Strong", "1.09.01": "Fair", "2.00.02": "Weak", "2.03.01": "Weak"}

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

    tables = {}
    for name in TABLES:
        with (folder / f"{name}.csv").open(encoding="utf-8", newline="") as file:
            tables[name] = list(csv.DictReader(file))
    data = json.dumps(website_data(tables), separators=(",", ":"))
    out = HERE.parent / "docs" / "site" / "data.js"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(f"window.GAMESCOPE = {data};\n", encoding="utf-8", newline="\n")
    print("Saved docs/site/data.js")
    return 0


if __name__ == "__main__":
    sys.exit(main())
