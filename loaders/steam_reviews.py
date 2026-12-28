"""Download Steam reviews into raw.steam_review: every one, or for Dota 2 those since December 2024.

    python loaders/steam_reviews.py                 # all five games
    python loaders/steam_reviews.py --apps 1971870

Stop it whenever you like (Ctrl-C) and run the same command to carry on: each page is saved in
one transaction with the cursor for the next. Later runs add the reviews posted since the last
run. Edits to reviews already saved are not picked up.

Each game's history is split into date ranges fetched in parallel, because Steam takes seconds
to answer. Requests still start at least a second apart.
"""

import argparse
import json
import sys
import threading
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from pathlib import Path

import psycopg
from psycopg.types.json import Jsonb

from db import ROOT, dsn

sys.path.insert(0, str(ROOT / "collectors"))
from common import fetch_parsed, log, setup_logging

URL = "https://api.steampowered.com/IUserReviewsService/GetAppReviews/v1/?input_json="
# The first day to download: each game's launch, except for Dota 2. It has 2.9 million reviews since
# 2013, and the patches studied start in February 2025. The 60 days before are fetched too.
START = {
    1971870: datetime(2023, 9, 19, tzinfo=UTC),
    1778820: datetime(2024, 1, 25, tzinfo=UTC),
    3564740: datetime(2025, 11, 14, tzinfo=UTC),
    2767030: datetime(2024, 12, 5, tzinfo=UTC),
    570: datetime(2025, 2, 1, tzinfo=UTC),
}
WORKERS = 4
SECONDS_BETWEEN_REQUESTS = 1.0
PAGE_SIZE = 100
RETRY_DELAYS = (5, 20, 60, 180)

INSERT_REVIEW = """
INSERT INTO raw.steam_review (
    recommendation_id, app_id, created_at, updated_at, voted_up,
    playtime_at_review, language, review_text, refunded, raw
) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
ON CONFLICT (recommendation_id) DO NOTHING
"""


class Pace:
    """Lets one request start at a time, at least a second after the last."""

    def __init__(self, seconds: float) -> None:
        self.seconds = seconds
        self.lock = threading.Lock()
        self.next_start = 0.0

    def wait(self) -> None:
        with self.lock:
            now = time.monotonic()
            start = max(now, self.next_start)
            self.next_start = start + self.seconds
        time.sleep(start - now)


def date_ranges(released: datetime, end: datetime) -> list[tuple[datetime, datetime]]:
    """Cover everything up to `end`: daily for the busy first month, then weekly."""
    early_access = (released - timedelta(days=60), released)
    return [early_access, *ranges_after(released, released, end)]


def ranges_after(
    start: datetime, released: datetime, end: datetime
) -> list[tuple[datetime, datetime]]:
    ranges = []
    while start < end:
        days = 1 if start < released + timedelta(days=28) else 7
        ranges.append((start, min(start + timedelta(days=days), end)))
        start = ranges[-1][1]
    return ranges


def page_url(app_id: int, start: datetime, end: datetime, cursor: str) -> str:
    query = {
        "appid": app_id,
        "filter": 1,  # most recent first; the only order that pages through everything
        "languages": ["all"],
        "purchase_type": 1,  # all; the default hides every review of a free game
        "filter_offtopic_activity": False,  # keep review bombs, they are part of the analysis
        "num_per_page": PAGE_SIZE,
        "date_range_start": int(start.timestamp()),
        "date_range_end": int(end.timestamp()) - 1,  # Steam includes both ends
        "cursor": cursor,
    }
    return URL + urllib.parse.quote(json.dumps(query))


def parse_page(body: str) -> dict:
    page = json.loads(body).get("response", {})
    if "query_summary" not in page:
        raise ValueError(f"unexpected response: {body[:200]}")
    return page


def without_nul(value):
    """Drop NUL characters, which PostgreSQL text can't hold."""
    if isinstance(value, str):
        return value.replace("\x00", "")
    if isinstance(value, dict):
        return {key: without_nul(item) for key, item in value.items()}
    return value


def review_row(app_id: int, review: dict) -> tuple:
    """Return the values for INSERT_REVIEW. The author's Steam ID is not kept."""
    author = {key: value for key, value in review["author"].items() if key != "steamid"}
    own_columns = ("recommendationid", "review", "author")
    rest = {key: value for key, value in review.items() if key not in own_columns}
    return (
        int(review["recommendationid"]),
        app_id,
        datetime.fromtimestamp(review["timestamp_created"], UTC),
        datetime.fromtimestamp(review["timestamp_updated"], UTC),
        review["voted_up"],
        author.get("playtime_at_review"),
        review["language"],
        without_nul(review.get("review", "")),
        review.get("refunded"),
        Jsonb(without_nul(rest | {"author": author})),
    )


def load_range(
    db: psycopg.Connection, pace: Pace, stop: threading.Event, key: tuple[int, datetime]
) -> None:
    """Fetch one date range from its saved position to the end."""
    app_id, start = key
    where = "WHERE app_id = %s AND range_start = %s"
    end, cursor, seen = db.execute(
        f"SELECT range_end, cursor, seen FROM raw.steam_review_backfill {where}", key
    ).fetchone()
    while not stop.is_set():
        pace.wait()
        label = f"{app_id} from {start:%Y-%m-%d}"
        page = fetch_parsed(page_url(app_id, start, end, cursor), parse_page, label, RETRY_DELAYS)
        reviews = page.get("reviews", [])
        expected = page.get("total_matching", 0)
        next_cursor = page.get("cursor") or cursor
        seen += len(reviews)
        # A short page can turn up mid-way, so it only ends the range once all are seen.
        finished = (
            not reviews or next_cursor == cursor or (len(reviews) < PAGE_SIZE and seen >= expected)
        )
        cursor = next_cursor
        with db.transaction(), db.cursor() as sql:
            sql.executemany(INSERT_REVIEW, [review_row(app_id, review) for review in reviews])
            sql.execute(
                "UPDATE raw.steam_review_backfill SET cursor = %s, seen = %s, expected = %s, "
                f"finished_at = CASE WHEN %s THEN now() END {where}",
                (cursor, seen, expected, finished, *key),
            )
        if finished:
            if seen < expected:
                log.warning("%s: Steam listed %s reviews but sent %s", label, expected, seen)
            return


def progress(db: psycopg.Connection, apps: list[int]) -> tuple[int, int, int]:
    """Return ranges finished, ranges in total, and reviews saved."""
    return db.execute(
        "SELECT count(finished_at), count(*), coalesce(sum(seen), 0) "
        "FROM raw.steam_review_backfill WHERE app_id = ANY(%s)",
        (apps,),
    ).fetchone()


def run(database: str, apps: list[int], max_seconds: float | None = None) -> int:
    """Load every unfinished range. Returns how many are still unfinished."""
    pace = Pace(SECONDS_BETWEEN_REQUESTS)
    stop = threading.Event()
    with psycopg.connect(database, autocommit=True) as db:
        if not db.execute("SELECT pg_try_advisory_lock(2767030)").fetchone()[0]:
            raise SystemExit("Another review download is already running.")
        now = datetime.now(UTC).replace(microsecond=0)
        for app_id in apps:
            released = START[app_id]
            covered = db.execute(
                "SELECT max(range_end) FROM raw.steam_review_backfill WHERE app_id = %s", (app_id,)
            ).fetchone()[0]
            if covered:
                ranges = ranges_after(covered, released, now)
            else:
                ranges = date_ranges(released, now)
            with db.transaction(), db.cursor() as sql:
                sql.executemany(
                    "INSERT INTO raw.steam_review_backfill (app_id, range_start, range_end) "
                    "VALUES (%s, %s, %s)",
                    [(app_id, *dates) for dates in ranges],
                )
        todo = db.execute(
            "SELECT app_id, range_start FROM raw.steam_review_backfill "
            "WHERE finished_at IS NULL AND app_id = ANY(%s) "
            "ORDER BY array_position(%s::int[], app_id), range_start",
            (apps, apps),
        ).fetchall()

        def work(key: tuple[int, datetime]) -> None:
            if stop.is_set():
                return
            try:
                with psycopg.connect(database, autocommit=True) as own:
                    load_range(own, pace, stop, key)
            except (OSError, ValueError, KeyError, psycopg.Error) as error:
                log.error("%s from %s: stopped, will resume: %r", *key, error)

        started = time.monotonic()
        with ThreadPoolExecutor(WORKERS) as pool:
            futures = [pool.submit(work, key) for key in todo]
            try:
                last_report = started
                while not all(future.done() for future in futures):
                    time.sleep(0.5)
                    now_running = time.monotonic()
                    if max_seconds and now_running - started > max_seconds:
                        stop.set()
                    if now_running - last_report > 60:
                        last_report = now_running
                        log.info("%s of %s date ranges, %s reviews", *progress(db, apps))
            except KeyboardInterrupt:
                log.info("Stopping after the pages in progress. Run again to carry on.")
                stop.set()
        finished, total, reviews = progress(db, apps)
        log.info("%s of %s date ranges done, %s reviews", finished, total, reviews)
        return total - finished


def main() -> int:
    parser = argparse.ArgumentParser(description="Download all Steam reviews.")
    parser.add_argument("--apps", type=int, nargs="+", choices=START, default=list(START))
    parser.add_argument("--env", type=Path, default=ROOT / ".env")
    parser.add_argument("--max-seconds", type=float, help="stop early, for testing")
    args = parser.parse_args()
    setup_logging("steam_reviews")
    return 1 if run(dsn(args.env), args.apps, args.max_seconds) else 0


if __name__ == "__main__":
    sys.exit(main())
