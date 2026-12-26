import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "collectors"))
import steam_prices as sp


class SteamPricesTest(unittest.TestCase):
    def response(self, **overrides):
        apps = {str(app_id): {"success": True, "data": []} for app_id in sp.GAMES}
        price = {"currency": "USD", "initial": 3999, "final": 2399, "discount_percent": 40}
        apps["1778820"]["data"] = {"price_overview": price}
        return json.dumps(apps | overrides)

    def test_paid_and_free_games(self):
        rows = {row["app_id"]: row for row in sp.parse_prices(self.response())}
        self.assertEqual(len(rows), len(sp.GAMES))
        self.assertEqual(rows[1778820]["price_cents"], 2399)
        self.assertEqual((rows[570]["currency"], rows[570]["price_cents"]), ("", 0))

    def test_rejects_missing_games(self):
        for bad in ("null", "{}", self.response(**{"570": {"success": False}})):
            with self.assertRaises(ValueError):
                sp.parse_prices(bad)


if __name__ == "__main__":
    unittest.main()
