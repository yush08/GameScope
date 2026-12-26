import json
import sys
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "collectors"), str(ROOT / "loaders")]
import tekken_replays as tr

PATCH = datetime(2026, 6, 1, tzinfo=UTC)
SPAN = timedelta(days=14)


def replay(**changes) -> dict:
    match = {"battle_at": 7000, "game_version": 30101, "battle_type": 2, "winner": 1}
    for player, user in (("p1", 11), ("p2", 22)):
        fields = {"user_id": user, "chara_id": user, "rating_before": 1500, "rank": 9}
        match |= {f"{player}_{key}": value for key, value in fields.items()}
        match |= {f"{player}_region_id": 4, f"{player}_name": "Someone"}
    return match | changes


class TekkenReplaysTest(unittest.TestCase):
    def test_sample_is_balanced_inside_the_range_and_covers_the_day(self):
        windows = tr.sample_windows(PATCH - SPAN, PATCH + SPAN, 6)
        self.assertEqual(len(windows), len(set(windows)))
        self.assertGreaterEqual(min(windows) - 700, (PATCH - SPAN).timestamp())
        self.assertLessEqual(max(windows), (PATCH + SPAN).timestamp())
        before = sum(window <= PATCH.timestamp() for window in windows)
        self.assertAlmostEqual(before, len(windows) / 2, delta=1)
        hours = [window // 3600 % 24 for window in windows]
        self.assertGreater(min(map(hours.count, range(24))), 20)

    def test_denser_sample_contains_the_sparser_one(self):
        sparse = tr.sample_windows(PATCH - SPAN, PATCH + SPAN, 6)
        dense = tr.sample_windows(PATCH - SPAN, PATCH + SPAN, 3)
        self.assertLess(set(sparse), set(dense))

    def test_rows_hide_players_and_drop_repeats(self):
        rows = tr.parse_window(json.dumps([replay(), replay()]).encode(), 7000)
        self.assertEqual(len(rows), 1)
        self.assertNotIn("Someone", rows[0])
        self.assertEqual(rows[0][1], tr.player_code(11))
        self.assertEqual(rows[0][6:10], (11, 22, 1500, 1500))

    def test_rejects_wrong_responses(self):
        for bad in ({"error": "busy"}, [replay(battle_at=6300)], [replay(battle_at=7001)]):
            with self.assertRaises(ValueError):
                tr.parse_window(json.dumps(bad).encode(), 7000)


if __name__ == "__main__":
    unittest.main()
