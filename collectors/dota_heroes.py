"""Save Dota 2 hero pick and win totals from OpenDota, one file per UTC day.

    python collectors/dota_heroes.py [output folder]

Writes YYYY-MM-DD.csv, by default into data/dota_heroes/, and does nothing if that day's
file exists. OpenDota only reports the last 7 days, so days nobody saved are lost.

Columns, one row per hero:
    rank1..rank8        last 7 days by rank, Herald (1) to Immortal (8), as OpenDota labels them
    pub_*_6d..pub_*_0d  all ranks, per UTC day; 0d is the capture day, so it is incomplete
"""

import csv
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT, fetch_parsed, log, setup_logging

OUT_DIR = ROOT / "data" / "dota_heroes"
URL = "https://api.opendota.com/api/heroStats"
RANKS = range(1, 9)
DAYS = 7
MIN_HEROES = 120  # 128 on Dec 26, 2026; far fewer means a broken response


def parse_heroes(body: str) -> list[dict]:
    """Return one flat row per hero, or raise ValueError if the response looks wrong."""
    heroes = json.loads(body)
    if not isinstance(heroes, list) or len(heroes) < MIN_HEROES:
        raise ValueError(f"unexpected response: {body[:200]}")
    try:
        return [_row(hero) for hero in heroes]
    except (KeyError, TypeError) as error:
        raise ValueError(f"unexpected hero fields: {error!r}") from error


def _row(hero: dict) -> dict:
    row = {"hero_id": hero["id"], "hero": hero["localized_name"]}
    for rank in RANKS:
        row[f"rank{rank}_pick"] = hero[f"{rank}_pick"]
        row[f"rank{rank}_win"] = hero[f"{rank}_win"]
    for kind in ("pick", "win"):
        trend = hero[f"pub_{kind}_trend"]
        if len(trend) != DAYS:
            raise ValueError(f"{hero['localized_name']}: {len(trend)} days, expected {DAYS}")
        for index, count in enumerate(trend):
            row[f"pub_{kind}_{DAYS - 1 - index}d"] = count
    return row


def collect(folder: Path = OUT_DIR, now: datetime | None = None) -> bool:
    """Save today's file. Returns False if it was already saved."""
    path = folder / f"{now or datetime.now(UTC):%Y-%m-%d}.csv"
    if path.exists():
        log.info("Dota 2 heroes: %s already saved", path.stem)
        return False
    rows = fetch_parsed(URL, parse_heroes, "Dota 2 heroes")
    captured_at = (now or datetime.now(UTC)).isoformat(timespec="seconds")
    folder.mkdir(parents=True, exist_ok=True)
    partial = path.with_suffix(".tmp")  # so an interrupted write can't pass for a full day
    with partial.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, ["captured_at", *rows[0]], lineterminator="\n")
        writer.writeheader()
        writer.writerows({"captured_at": captured_at, **row} for row in rows)
    partial.replace(path)
    log.info("Dota 2 heroes: saved %s heroes for %s", len(rows), path.stem)
    return True


def main() -> int:
    setup_logging("dota_heroes")
    try:
        collect(Path(sys.argv[1]) if len(sys.argv) > 1 else OUT_DIR)
    except (OSError, ValueError) as error:
        log.error("Dota 2 heroes: gave up: %s", error)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
