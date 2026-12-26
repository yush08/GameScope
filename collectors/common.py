"""Fetching, retrying and logging shared by the collectors. Standard library only."""

import csv
import logging
import sys
import time
import urllib.request
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RETRY_DELAYS = (5, 20, 60)

log = logging.getLogger("gamescope")


def fetch(url: str) -> str:
    request = urllib.request.Request(url, headers={"User-Agent": "GameScope/0.1"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read().decode("utf-8")


def fetch_parsed[T](
    url: str, parse: Callable[[str], T], label: str, delays: tuple[int, ...] = RETRY_DELAYS
) -> T:
    """Fetch and parse, retrying with growing delays. Raises after the last try.

    `parse` must raise ValueError when the response is unusable.
    """
    for delay in (*delays, None):
        try:
            return parse(fetch(url))
        except (OSError, ValueError) as error:  # URLError and timeouts are OSErrors
            if delay is None:
                raise
            log.warning("%s: %s, retrying in %ss", label, error, delay)
            time.sleep(delay)
    raise AssertionError("unreachable")


def save_daily(
    folder: Path, label: str, get_rows: Callable[[], list[dict]], now: datetime | None = None
) -> bool:
    """Save one CSV per UTC day. Returns False, without fetching, if today's exists."""
    path = folder / f"{now or datetime.now(UTC):%Y-%m-%d}.csv"
    if path.exists():
        log.info("%s: %s already saved", label, path.stem)
        return False
    rows = get_rows()
    captured_at = (now or datetime.now(UTC)).isoformat(timespec="seconds")
    folder.mkdir(parents=True, exist_ok=True)
    partial = path.with_suffix(".tmp")  # so an interrupted write can't pass for a full day
    with partial.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, ["captured_at", *rows[0]], lineterminator="\n")
        writer.writeheader()
        writer.writerows({"captured_at": captured_at, **row} for row in rows)
    partial.replace(path)
    log.info("%s: saved %s rows for %s", label, len(rows), path.stem)
    return True


def setup_logging(name: str) -> None:
    folder = ROOT / "logs"
    folder.mkdir(exist_ok=True)
    handlers: list[logging.Handler] = [
        logging.FileHandler(folder / f"{name}.log", encoding="utf-8")
    ]
    if sys.stderr is not None:  # None under pythonw
        handlers.append(logging.StreamHandler())
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", handlers=handlers
    )
