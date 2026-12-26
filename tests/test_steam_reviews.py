import itertools
import sys
import unittest
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "collectors"), str(ROOT / "loaders")]
import steam_reviews as sr


class SteamReviewsTest(unittest.TestCase):
    def test_ranges_cover_everything_once(self):
        end = datetime(2026, 12, 26, 9, 30, tzinfo=UTC)
        for released in sr.RELEASED.values():
            ranges = sr.date_ranges(released, end)
            self.assertLess(ranges[0][0], released)
            self.assertEqual(ranges[-1][1], end)
            for (_, previous_end), (start, _) in itertools.pairwise(ranges):
                self.assertEqual(previous_end, start)

    def test_update_starts_where_the_last_run_ended(self):
        released = sr.RELEASED[1971870]
        covered, end = datetime(2026, 12, 1, 5, tzinfo=UTC), datetime(2026, 12, 10, tzinfo=UTC)
        ranges = sr.ranges_after(covered, released, end)
        self.assertEqual((ranges[0][0], ranges[-1][1], len(ranges)), (covered, end, 2))
        self.assertEqual(sr.ranges_after(end, released, end), [])

    def test_row_drops_steam_id_and_nul(self):
        review = {
            "recommendationid": "7",
            "author": {"steamid": "765", "playtime_at_review": 90},
            "language": "english",
            "review": "go\x00od",
            "timestamp_created": 0,
            "timestamp_updated": 60,
            "voted_up": True,
            "hardware": {"cpu_name": "x\x00"},
        }
        row = sr.review_row(570, review)
        self.assertEqual(row[0], 7)
        self.assertEqual((row[5], row[7]), (90, "good"))
        self.assertEqual(row[9].obj["author"], {"playtime_at_review": 90})
        self.assertEqual(row[9].obj["hardware"], {"cpu_name": "x"})

    def test_rejects_unexpected_response(self):
        with self.assertRaises(ValueError):
            sr.parse_page('{"response": {}}')


if __name__ == "__main__":
    unittest.main()
