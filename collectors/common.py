"""Fetching, retrying and logging shared by the collectors. Standard library only."""

import logging
import sys
import time
import urllib.request
from collections.abc import Callable
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RETRY_DELAYS = (5, 20, 60)

log = logging.getLogger("gamescope")


def fetch(url: str) -> str:
    request = urllib.request.Request(url, headers={"User-Agent": "GameScope/0.1"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read().decode("utf-8")


def fetch_parsed[T](url: str, parse: Callable[[str], T], label: str) -> T:
    """Fetch and parse, retrying with growing delays. Raises after the last try.

    `parse` must raise ValueError when the response is unusable.
    """
    for delay in (*RETRY_DELAYS, None):
        try:
            return parse(fetch(url))
        except (OSError, ValueError) as error:  # URLError and timeouts are OSErrors
            if delay is None:
                raise
            log.warning("%s: %s, retrying in %ss", label, error, delay)
            time.sleep(delay)
    raise AssertionError("unreachable")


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
