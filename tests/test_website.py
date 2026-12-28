"""The website's data file must match the tables it was made from."""

import csv
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def table(name: str) -> list[dict]:
    path = ROOT / "dashboard" / "tables" / f"{name}.csv"
    with path.open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


class WebsiteDataTest(unittest.TestCase):
    def setUp(self):
        text = (ROOT / "docs" / "site" / "data.js").read_text(encoding="utf-8")
        data = text.removeprefix("window.GAMESCOPE = ").rstrip().removesuffix(";")
        self.reviews = json.loads(data)["reviews"]
        self.patches = {patch["version"]: patch for patch in json.loads(data)["patches"]}

    def test_every_character_result_matches(self):
        rows = table("patch_impact")
        shown = {
            (version, character["name"]): character
            for version, patch in self.patches.items()
            for character in patch["characters"]
        }
        self.assertEqual(len(shown), len(rows))
        for row in rows:
            character = shown[row["version"], row["character"]]
            self.assertEqual(character["kind"], row["change_type"])
            self.assertAlmostEqual(character["effect"], float(row["effect"]) * 100, places=3)
            self.assertAlmostEqual(character["drift"], float(row["drift_before"]) * 100, places=3)

    def test_every_verdict_matches(self):
        rows = table("patch_verdict")
        self.assertEqual(sum("verdict" in p for p in self.patches.values()), len(rows))
        for row in rows:
            verdict = self.patches[row["version"]]["verdict"]
            self.assertEqual(verdict["result"], row["verdict"])
            self.assertEqual(verdict["evidence"] is not None, row["verdict"] == "worked")
            self.assertAlmostEqual(verdict["effect"], float(row["intended_effect"]) * 100, places=3)

    def test_every_day_is_included(self):
        days = sum(len(c["daily"]) for p in self.patches.values() for c in p["characters"])
        self.assertEqual(days, len(table("character_daily")))

    def test_every_review_change_matches(self):
        rows = table("patch_reviews")
        patches = [(game["game"], p) for game in self.reviews for p in game["patches"]]
        shown_order = [(game, p["version"]) for game, p in patches]
        self.assertEqual(shown_order, [(r["game"], r["version"]) for r in rows])
        for (_, shown), row in zip(patches, rows, strict=True):
            self.assertAlmostEqual(shown["change"], shown["after"] - shown["before"], delta=0.02)
            self.assertAlmostEqual(shown["after"], float(row["share_after"]) * 100, places=3)
            unusual = abs(float(row["change"])) > float(row["usual_limit"])
            self.assertEqual(unusual, shown["verdict"] != "usual range")
        self.assertEqual(
            sum(len(game["weekly"]) for game in self.reviews), len(table("reviews_weekly"))
        )

    def test_dota_verdict_matches_its_heroes(self):
        text = (ROOT / "docs" / "site" / "dota.js").read_text(encoding="utf-8")
        data = text.removeprefix("window.GAMESCOPE_DOTA = ").rstrip().removesuffix(";")
        for patch in json.loads(data)["patches"]:
            sign = {"buff": 1, "nerf": -1}
            moves = [
                hero["effect"] * sign[hero["kind"]]
                for hero in patch["characters"]
                if hero["kind"] in sign
            ]
            self.assertEqual(len(moves), patch["verdict"]["targeted"])
            self.assertAlmostEqual(sum(moves) / len(moves), patch["verdict"]["effect"], delta=0.01)
            self.assertEqual(sum(move > 0 for move in moves), patch["verdict"]["moved"])


if __name__ == "__main__":
    unittest.main()
