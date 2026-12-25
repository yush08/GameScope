import csv
import json
import sys
import unittest
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "collectors"))
import common
import dota_heroes as dh

NOW = datetime(2026, 12, 26, 0, 13, tzinfo=UTC)


def response(heroes=128, days=7, **changes):
    hero = {"localized_name": "Axe", "pub_pick_trend": list(range(10, 10 + days))}
    hero["pub_win_trend"] = list(range(days))
    for rank in range(1, 9):
        hero |= {f"{rank}_pick": rank * 10, f"{rank}_win": rank}
    return json.dumps([{"id": i, **hero, **changes} for i in range(heroes)])


class DotaHeroesTest(unittest.TestCase):
    def test_days_are_labelled_by_age(self):
        row = dh.parse_heroes(response())[0]
        self.assertEqual((row["pub_pick_6d"], row["pub_pick_0d"]), (10, 16))
        self.assertEqual((row["rank8_pick"], row["rank8_win"]), (80, 8))

    def test_rejects_broken_responses(self):
        for bad in ("{}", "<html>", response(heroes=5), response(days=6), '[{"id": 1}]'):
            with self.assertRaises(ValueError):
                dh.parse_heroes(bad)
        with self.assertRaises(ValueError):
            dh.parse_heroes(json.dumps([{"id": i} for i in range(128)]))

    def test_saves_once_a_day(self):
        with (
            TemporaryDirectory() as name,
            patch.object(common, "fetch", return_value=response()) as fetch,
        ):
            folder = Path(name) / "new"
            self.assertTrue(dh.collect(folder, NOW))
            self.assertFalse(dh.collect(folder, NOW.replace(hour=23)))
            self.assertEqual(fetch.call_count, 1)
            self.assertEqual([p.name for p in folder.iterdir()], ["2026-12-26.csv"])
            with (folder / "2026-12-26.csv").open(newline="", encoding="utf-8") as file:
                self.assertEqual(len(list(csv.DictReader(file))), 128)

    def test_failure_leaves_no_file(self):
        with (
            TemporaryDirectory() as name,
            patch.object(common, "fetch", side_effect=OSError("down")),
            patch("time.sleep"),
        ):
            with self.assertRaises(OSError):
                dh.collect(Path(name), NOW)
            self.assertEqual(list(Path(name).iterdir()), [])


if __name__ == "__main__":
    unittest.main()
