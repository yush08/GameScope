"""Snapshot current Steam player counts, one row per game per hour.

Steam only reports the count right now, so an hour that is missed is lost.
Uses the standard library only, so it runs on any Python 3.12 with no setup:

    python collectors/steam_players.py [output folder]

Writes one CSV per UTC month, by default into data/steam_players/.
"""

import csv
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT, fetch_parsed, log, setup_logging

OUT_DIR = ROOT / "data" / "steam_players"
URL = "https://api.steampowered.com/ISteamUserStats/GetNumberOfCurrentPlayers/v1/?appid={}"

GAMES = {
    2767030: "Marvel Rivals",
    1778820: "Tekken 8",
    1971870: "Mortal Kombat 1",
    3564740: "Where Winds Meet",
    570: "Dota 2",
}

FIELDS = ("app_id", "captured_hour", "captured_at", "player_count")


def parse_count(body: str) -> int:
    """Return the player count, or raise ValueError if Steam gave no usable one."""
    response = json.loads(body).get("response", {})
    count = response.get("player_count")
    if response.get("result") != 1 or not isinstance(count, int):
        raise ValueError(f"unexpected response: {body[:200]}")
    return count


def save(folder: Path, app_id: int, count: int, at: datetime) -> bool:
    """Append one snapshot. Returns False if this game already has one this hour."""
    hour = at.replace(minute=0, second=0, microsecond=0).isoformat()
    path = folder / f"{at:%Y-%m}.csv"
    is_new_file = not path.exists()
    if not is_new_file:
        with path.open(newline="", encoding="utf-8") as file:
            if any(
                row["app_id"] == str(app_id) and row["captured_hour"] == hour
                for row in csv.DictReader(file)
            ):
                return False
    folder.mkdir(parents=True, exist_ok=True)
    with path.open("a", newline="", encoding="utf-8") as file:
        writer = csv.writer(file, lineterminator="\n")
        if is_new_file:
            writer.writerow(FIELDS)
        writer.writerow((app_id, hour, at.isoformat(timespec="seconds"), count))
    return True


def collect(folder: Path = OUT_DIR) -> int:
    """Snapshot every game. Returns how many failed; one failure never stops the rest."""
    failures = 0
    for app_id, name in GAMES.items():
        try:
            count = fetch_parsed(URL.format(app_id), parse_count, name)
        except (OSError, ValueError) as error:
            log.error("%s: gave up: %s", name, error)
            failures += 1
            continue
        new = save(folder, app_id, count, datetime.now(UTC))
        log.info("%s: %s players%s", name, count, "" if new else " (hour already saved)")
    return failures


def main() -> int:
    setup_logging("steam_players")
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else OUT_DIR
    return 1 if collect(folder) else 0


if __name__ == "__main__":
    sys.exit(main())
