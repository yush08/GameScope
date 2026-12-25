import csv
import sys
import unittest
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "collectors"))
import common
import steam_players as sp

GOOD = '{"response":{"player_count":5352,"result":1}}'


def read_counts(path):
    with path.open(newline="", encoding="utf-8") as file:
        return [row["player_count"] for row in csv.DictReader(file)]


class SteamPlayersTest(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(sp.parse_count(GOOD), 5352)
        for bad in ('{"response":{"result":42}}', "{}", "<html>"):
            with self.assertRaises(ValueError):
                sp.parse_count(bad)

    def test_one_row_per_game_per_hour(self):
        with TemporaryDirectory() as name:
            folder = Path(name) / "new"
            self.assertTrue(sp.save(folder, 1, 10, datetime(2026, 12, 31, 23, 1, tzinfo=UTC)))
            self.assertFalse(sp.save(folder, 1, 99, datetime(2026, 12, 31, 23, 59, tzinfo=UTC)))
            self.assertTrue(sp.save(folder, 2, 20, datetime(2026, 12, 31, 23, 59, tzinfo=UTC)))
            self.assertTrue(sp.save(folder, 1, 30, datetime(2027, 1, 1, 0, 0, tzinfo=UTC)))
            self.assertEqual(read_counts(folder / "2026-12.csv"), ["10", "20"])
            self.assertEqual(read_counts(folder / "2027-01.csv"), ["30"])

    def test_retries_then_succeeds(self):
        with (
            patch.object(common, "fetch", side_effect=[OSError("429"), GOOD]),
            patch("time.sleep"),
        ):
            self.assertEqual(common.fetch_parsed("url", sp.parse_count, "game"), 5352)

    def test_one_failure_does_not_stop_the_rest(self):
        def fetch(url):
            if url.endswith("2767030"):
                raise OSError("down")
            return GOOD

        with (
            TemporaryDirectory() as folder,
            patch.object(common, "fetch", fetch),
            patch("time.sleep"),
        ):
            self.assertEqual(sp.collect(Path(folder)), 1)
            (path,) = Path(folder).glob("*.csv")
            self.assertEqual(len(read_counts(path)), len(sp.GAMES) - 1)


if __name__ == "__main__":
    unittest.main()
