"""Download a sample of public Dota 2 matches around a date into raw.dota_match.

    python loaders/dota_matches.py 2026-09-15T18:44

OpenDota returns the 100 public matches just below a given match ID, and IDs rise with time. This
fetches one page every `--step` IDs in a fixed shuffled order, so a download stopped early is still
balanced before and after the date. The free tier allows 3,000 calls a day: when they run out it
waits for more. Rerun it to carry on.
"""

import argparse
import json
import random
import sys
import time
import urllib.request
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from http.client import HTTPException
from pathlib import Path

import psycopg

from db import ROOT, dsn

sys.path.insert(0, str(ROOT / "collectors"))
from common import log, setup_logging

URL = "https://api.opendota.com/api/publicMatches"
SECONDS_BETWEEN_REQUESTS = 1.1
RETRY_DELAYS = (5, 60, 600)
MAX_FAILURES_IN_A_ROW = 5
CALLS_TO_LEAVE = 50
QUOTA_WAIT = 3600
ERRORS = (OSError, HTTPException, ValueError)

INSERT = """
INSERT INTO raw.dota_match (
    match_id, started_at, duration, radiant_win, game_mode, lobby_type,
    avg_rank_tier, num_rank_tier, cluster, radiant_team, dire_team
) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s::smallint[], %s::smallint[])
ON CONFLICT DO NOTHING
"""


def parse_page(body: bytes, below: int | None) -> list[dict]:
    """Return the matches, newest first. Raises ValueError if this isn't the page asked for."""
    matches = json.loads(body)
    if not isinstance(matches, list) or not matches:
        raise ValueError(f"unexpected response: {body[:200]!r}")
    if below is not None and max(match["match_id"] for match in matches) >= below:
        raise ValueError(f"page holds matches that aren't below {below}")
    return sorted(matches, key=lambda match: -match["match_id"])


def to_row(match: dict) -> tuple:
    return (
        match["match_id"],
        datetime.fromtimestamp(match["start_time"], UTC),
        match["duration"],
        match["radiant_win"],
        match["game_mode"],
        match["lobby_type"],
        match.get("avg_rank_tier"),
        match.get("num_rank_tier"),
        match.get("cluster"),
        match["radiant_team"],
        match["dire_team"],
    )


def fetch_page(below: int | None = None) -> tuple[list[dict], int | None]:
    """Return a page and how many calls are left today."""
    url = URL if below is None else f"{URL}?less_than_match_id={below}"
    for delay in (*RETRY_DELAYS, None):
        started = time.monotonic()
        try:
            request = urllib.request.Request(url, headers={"User-Agent": "GameScope/0.1"})
            with urllib.request.urlopen(request, timeout=30) as response:
                left = response.headers.get("X-Rate-Limit-Remaining-Day")
                matches = parse_page(response.read(), below)
            time.sleep(max(0, SECONDS_BETWEEN_REQUESTS - (time.monotonic() - started)))
            return matches, int(left) if left else None
        except ERRORS as error:
            if delay is None:
                raise
            log.warning("below %s: %s, retrying in %ss", below, error, delay)
            time.sleep(delay)
    raise AssertionError("unreachable")


def find_match_id(when: datetime, start_time_of: Callable[[int], int], low: int, high: int) -> int:
    """Return a match ID from within about half an hour of `when`, by narrowing low..high."""
    target = when.timestamp()
    low_time, high_time = start_time_of(low), start_time_of(high)
    if not low_time <= target <= high_time:
        raise ValueError(f"{when} is outside the matches searched")
    for _ in range(30):
        share = (target - low_time) / max(1, high_time - low_time)
        guess = low + int((high - low) * min(max(share, 0.02), 0.98))
        guess_time = start_time_of(guess)
        if abs(guess_time - target) < 1800 or high - low < 1000:
            return guess
        if guess_time < target:
            low, low_time = guess, guess_time
        else:
            high, high_time = guess, guess_time
    raise ValueError(f"can't find a match near {when}")


def sample_pages(first: int, last: int, step: int) -> list[int]:
    """Return the page positions in the range, on a fixed grid and in a fixed shuffled order.

    The order depends only on each position, so slightly different ends don't reshuffle the rest.
    """
    pages = range(-(-first // step) * step, last + 1, step)
    return sorted(pages, key=lambda page: random.Random(page).random())


def run(database: str, pages: list[int], max_pages: int | None = None) -> int:
    """Load the pages not yet saved. Returns how many are still missing."""
    with psycopg.connect(database, autocommit=True) as db:
        if not db.execute("SELECT pg_try_advisory_lock(570)").fetchone()[0]:
            raise SystemExit("Another Dota 2 download is already running.")
        db.execute("SET client_min_messages = warning")
        db.execute((ROOT / "db" / "dota.sql").read_text(encoding="utf-8"))
        done = {row[0] for row in db.execute("SELECT below_match_id FROM raw.dota_page")}
        todo = [page for page in pages if page not in done]
        log.info("%s pages sampled, %s to fetch", len(pages), len(todo))
        fetched = failures = saved = 0
        for page in todo[:max_pages]:
            try:
                matches, left = fetch_page(page)
            except ERRORS as error:
                failures += 1
                log.error("below %s: skipped until the next run: %s", page, error)
                if failures == MAX_FAILURES_IN_A_ROW:
                    log.error("Too many failures in a row, stopping. Run again to carry on.")
                    break
                continue
            failures = 0
            with db.transaction(), db.cursor() as sql:
                sql.executemany(INSERT, [to_row(match) for match in matches])
                sql.execute(
                    "INSERT INTO raw.dota_page (below_match_id, matches) VALUES (%s, %s)",
                    (page, len(matches)),
                )
            fetched += 1
            saved += len(matches)
            if fetched % 100 == 0:
                log.info(
                    "%s of %s pages, %s matches, %s calls left", fetched, len(todo), saved, left
                )
            if left is not None and left <= CALLS_TO_LEAVE:
                log.info("Today's free calls are used up, checking again in an hour")
                time.sleep(QUOTA_WAIT)
        log.info("Saved %s pages and %s matches this run", fetched, saved)
        return len(todo) - fetched


def main() -> int:
    parser = argparse.ArgumentParser(description="Download sampled Dota 2 matches.")
    parser.add_argument("around", type=datetime.fromisoformat, help="patch time, UTC")
    parser.add_argument("--days", type=int, default=14, help="days either side")
    parser.add_argument("--step", type=int, default=3600, help="match IDs between pages")
    parser.add_argument("--max-pages", type=int, help="stop early, for testing")
    parser.add_argument("--env", type=Path, default=ROOT / ".env")
    args = parser.parse_args()
    centre = args.around.replace(tzinfo=UTC)
    span = timedelta(days=args.days)
    setup_logging("dota_matches")
    try:
        newest = fetch_page()[0][0]["match_id"]

        def start_time_of(match_id: int) -> int:
            return fetch_page(match_id)[0][0]["start_time"]

        # About 1.6 million IDs a day, so this reaches back roughly six months.
        oldest = newest - 300_000_000
        first = find_match_id(centre - span, start_time_of, oldest, newest)
        last = find_match_id(min(centre + span, datetime.now(UTC)), start_time_of, first, newest)
        log.info("Match IDs %s to %s", first, last)
        pages = sample_pages(first, last, args.step)
        return 1 if run(dsn(args.env), pages, args.max_pages) else 0
    except KeyboardInterrupt:
        log.info("Stopped. Run again to carry on.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
