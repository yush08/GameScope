import json
import sys
import unittest
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "loaders"))
from dota_matches import find_match_id, parse_page, sample_pages


class DotaMatches(unittest.TestCase):
    def test_page_must_be_below_the_id_asked_for(self):
        body = json.dumps([{"match_id": 5}, {"match_id": 9}]).encode()
        self.assertEqual([m["match_id"] for m in parse_page(body, 10)], [9, 5])
        with self.assertRaises(ValueError):
            parse_page(body, 9)

    def test_errors_and_empty_pages_are_rejected(self):
        for body in (b'{"error": "rate limit exceeded"}', b"[]", b"<html>"):
            with self.assertRaises(ValueError):
                parse_page(body, 10)

    def test_order_survives_a_change_of_range(self):
        pages = sample_pages(1000, 100_000, 100)
        shorter = sample_pages(1500, 99_000, 100)
        self.assertEqual(shorter, [page for page in pages if 1500 <= page <= 99_000])
        self.assertNotEqual(pages, sorted(pages))

    def test_an_early_stop_is_balanced(self):
        pages = sample_pages(0, 1_000_000, 100)[:2000]
        self.assertAlmostEqual(sum(page < 500_000 for page in pages) / 2000, 0.5, delta=0.04)

    def test_finds_a_match_id_when_ids_are_uneven(self):
        def start_time_of(match_id):
            return int(1_780_000_000 + match_id**1.2)

        when = datetime.fromtimestamp(1_780_000_000 + 9_000_000, UTC)
        found = find_match_id(when, start_time_of, 0, 10_000_000)
        self.assertLess(abs(start_time_of(found) - when.timestamp()), 1800)
        with self.assertRaises(ValueError):
            find_match_id(datetime(2020, 1, 1, tzinfo=UTC), start_time_of, 0, 10_000_000)


if __name__ == "__main__":
    unittest.main()
