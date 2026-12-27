"""Download a sample of Tekken 8 ranked matches around a date into raw.tekken_replay.

    python loaders/tekken_replays.py 2026-06-01             # 14 days either side
    python loaders/tekken_replays.py 2026-06-01 --every 3   # twice as many matches

Wavu Wank serves matches in 700-second windows and asks for one request at a time. This fetches
one window in every `--every`, spread evenly over the days and hours, in shuffled order, so a
download stopped early is still balanced before and after the date. Rerun it to carry on.
"""

import argparse
import gzip
import hashlib
import json
import random
import sys
import time
import urllib.request
from datetime import UTC, datetime, timedelta
from http.client import HTTPException
from pathlib import Path

import psycopg

from db import ROOT, dsn

sys.path.insert(0, str(ROOT / "collectors"))
from common import log, setup_logging

URL = "https://wank.wavu.wiki/api/replays?before="
WINDOW_SECONDS = 700
SECONDS_BETWEEN_REQUESTS = 1.0
RETRY_DELAYS = (10, 60, 300)
MAX_FAILURES_IN_A_ROW = 3
ERRORS = (OSError, EOFError, HTTPException, ValueError)  # HTTPException: connection cut mid-reply

COPY = """
COPY raw.tekken_replay (
    battle_at, p1_player, p2_player, game_version, battle_type, winner,
    p1_character, p2_character, p1_rating, p2_rating, p1_rank, p2_rank, p1_region, p2_region
) FROM STDIN
"""


def sample_windows(start: datetime, end: datetime, every: int) -> list[int]:
    """Return the end times of the sampled windows that lie wholly inside the range.

    They sit on a fixed grid, so ranges can overlap without fetching or storing a match twice.
    """
    step = WINDOW_SECONDS * every
    first = int(start.timestamp()) + WINDOW_SECONDS
    windows = list(range(-(-first // step) * step, int(end.timestamp()) + 1, step))
    random.Random(8).shuffle(windows)
    return windows


def player_code(user_id: int) -> int:
    """Turn an account ID into a fixed code, enough to tell players apart but not name them."""
    digest = hashlib.blake2b(str(user_id).encode(), digest_size=8, key=b"gamescope").digest()
    return int.from_bytes(digest, "big", signed=True)


def parse_window(body: bytes, window_end: int) -> list[tuple]:
    """Return the rows for COPY. Raises ValueError if the response isn't this window."""
    replays = json.loads(body)
    if not isinstance(replays, list):
        raise ValueError(f"unexpected response: {body[:200]!r}")  # noqa: TRY004 (retried like any bad reply)
    rows = {}
    for replay in replays:
        if not window_end - WINDOW_SECONDS < replay["battle_at"] <= window_end:
            raise ValueError(f"match at {replay['battle_at']} is outside window {window_end}")
        players = player_code(replay["p1_user_id"]), player_code(replay["p2_user_id"])
        rows[replay["battle_at"], *players] = (
            datetime.fromtimestamp(replay["battle_at"], UTC),
            *players,
            replay["game_version"],
            replay["battle_type"],
            replay["winner"],
            *(
                replay[f"{player}_{field}"]
                for field in ("chara_id", "rating_before", "rank", "region_id")
                for player in ("p1", "p2")
            ),
        )
    return list(rows.values())


def fetch_window(window_end: int) -> list[tuple]:
    headers = {"User-Agent": "GameScope/0.1", "Accept-Encoding": "gzip"}
    for delay in (*RETRY_DELAYS, None):
        try:
            request = urllib.request.Request(f"{URL}{window_end}", headers=headers)
            with urllib.request.urlopen(request, timeout=90) as response:
                body = response.read()
                if response.headers.get("Content-Encoding") == "gzip":
                    body = gzip.decompress(body)
            return parse_window(body, window_end)
        except ERRORS as error:
            if delay is None:
                raise
            log.warning("window %s: %s, retrying in %ss", window_end, error, delay)
            time.sleep(delay)
    raise AssertionError("unreachable")


def run(database: str, windows: list[int], max_windows: int | None = None) -> int:
    """Load the windows not yet saved. Returns how many are still missing."""
    with psycopg.connect(database, autocommit=True) as db:
        if not db.execute("SELECT pg_try_advisory_lock(1778820)").fetchone()[0]:
            raise SystemExit("Another Tekken 8 download is already running.")
        saved = db.execute("SELECT extract(epoch FROM window_end)::bigint FROM raw.tekken_window")
        done = {row[0] for row in saved}
        todo = [window for window in windows if window not in done]
        log.info("%s windows sampled, %s to fetch", len(windows), len(todo))
        fetched = failures = matches = 0
        for window in todo[:max_windows]:
            started = time.monotonic()
            try:
                rows = fetch_window(window)
            except ERRORS as error:
                failures += 1
                log.error("window %s: skipped until the next run: %s", window, error)
                if failures == MAX_FAILURES_IN_A_ROW:
                    log.error("Too many failures in a row, stopping. Run again to carry on.")
                    break
                continue
            failures = 0
            with db.transaction(), db.cursor() as sql:
                with sql.copy(COPY) as copy:
                    for row in rows:
                        copy.write_row(row)
                sql.execute(
                    "INSERT INTO raw.tekken_window (window_end, replays) VALUES (%s, %s)",
                    (datetime.fromtimestamp(window, UTC), len(rows)),
                )
            fetched += 1
            matches += len(rows)
            if fetched % 20 == 0:
                log.info("%s of %s windows, %s matches", fetched, len(todo), matches)
            time.sleep(max(0, SECONDS_BETWEEN_REQUESTS - (time.monotonic() - started)))
        log.info("Saved %s windows and %s matches this run", fetched, matches)
        return len(todo) - fetched


def main() -> int:
    parser = argparse.ArgumentParser(description="Download sampled Tekken 8 matches.")
    parser.add_argument("around", type=datetime.fromisoformat, help="patch time, UTC")
    parser.add_argument("--days", type=int, default=14, help="days either side")
    parser.add_argument("--every", type=int, default=6, help="fetch one window in this many")
    parser.add_argument("--max-windows", type=int, help="stop early, for testing")
    parser.add_argument("--env", type=Path, default=ROOT / ".env")
    args = parser.parse_args()
    centre = args.around.replace(tzinfo=UTC)
    span = timedelta(days=args.days)
    setup_logging("tekken_replays")
    windows = sample_windows(centre - span, min(centre + span, datetime.now(UTC)), args.every)
    try:
        return 1 if run(dsn(args.env), windows, args.max_windows) else 0
    except KeyboardInterrupt:
        log.info("Stopped. Run again to carry on.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
