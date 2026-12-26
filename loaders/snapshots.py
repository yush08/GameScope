"""Load the collected CSV snapshots into the raw tables.

    python loaders/snapshots.py

Reads two copies and keeps the first row seen for each key: GitHub's, from the `data` branch,
and this computer's, from data/. Safe to rerun; only new rows are inserted.
"""

import csv
import io
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path

import psycopg
from psycopg.types.json import Jsonb

from db import ROOT, dsn

sys.path.insert(0, str(ROOT / "collectors"))
from common import log, setup_logging

BRANCH = "origin/data"


def git(*args: str) -> str:
    result = subprocess.run(
        ["git", *args], cwd=ROOT, capture_output=True, check=True, encoding="utf-8"
    )
    return result.stdout


def csv_files(name: str) -> Iterator[tuple[str, str]]:
    """Yield (file stem, contents) for one dataset, GitHub's copy first."""
    for path in git("ls-tree", "-r", "--name-only", BRANCH, f"{name}/").splitlines():
        yield Path(path).stem, git("show", f"{BRANCH}:{path}")
    for path in sorted((ROOT / "data" / name).glob("*.csv")):
        yield path.stem, path.read_text(encoding="utf-8")


def player_rows(_: str, row: dict) -> tuple:
    return row["app_id"], row["captured_hour"], row["captured_at"], row["player_count"]


def price_rows(day: str, row: dict) -> tuple:
    paid = row["currency"] or None
    return row["app_id"], day, paid, row["price_cents"], row["discount_pct"], Jsonb(row)


def hero_rows(day: str, row: dict) -> tuple:
    own_columns = ("captured_at", "hero_id", "hero")
    stats = {key: int(value) for key, value in row.items() if key not in own_columns}
    return row["hero_id"], day, row["captured_at"], row["hero"], Jsonb(stats)


DATASETS = {
    "steam_players": (
        player_rows,
        "raw.steam_player_snapshot (app_id, captured_hour, captured_at, player_count)",
    ),
    "steam_prices": (
        price_rows,
        "raw.steam_app_snapshot (app_id, captured_on, currency, price_cents, discount_pct, raw)",
    ),
    "dota_heroes": (
        hero_rows,
        "raw.dota_hero_snapshot (hero_id, captured_on, captured_at, hero, stats)",
    ),
}


def main() -> int:
    setup_logging("snapshots")
    try:
        git("fetch", "--quiet", "origin", "data:refs/remotes/origin/data")
    except subprocess.CalledProcessError as error:
        log.warning("Can't reach GitHub, using the last copy fetched: %s", error.stderr.strip())
    with psycopg.connect(dsn()) as db, db.cursor() as sql:
        for name, (to_row, target) in DATASETS.items():
            rows = [
                to_row(stem, row)
                for stem, text in csv_files(name)
                for row in csv.DictReader(io.StringIO(text))
            ]
            if not rows:
                log.info("%s: nothing collected yet", name)
                continue
            values = ", ".join(["%s"] * len(rows[0]))
            sql.executemany(f"INSERT INTO {target} VALUES ({values}) ON CONFLICT DO NOTHING", rows)
            log.info("%s: %s rows read, %s new", name, len(rows), sql.rowcount)
    return 0


if __name__ == "__main__":
    sys.exit(main())
