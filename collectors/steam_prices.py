"""Save each game's US Steam price, one file per UTC day.

    python collectors/steam_prices.py [output folder]

Writes YYYY-MM-DD.csv, by default into data/steam_prices/. Steam only shows today's price.
"""

import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT, fetch_parsed, log, save_daily, setup_logging
from steam_players import GAMES

OUT_DIR = ROOT / "data" / "steam_prices"
URL = "https://store.steampowered.com/api/appdetails?cc=us&filters=price_overview&appids="


def parse_prices(body: str) -> list[dict]:
    """Return one row per game. Free games have no currency and cost 0."""
    apps = json.loads(body)
    rows = []
    for app_id in GAMES:
        app = apps.get(str(app_id)) if isinstance(apps, dict) else None
        if not app or not app.get("success"):
            raise ValueError(f"no price for {app_id}: {body[:200]}")
        price = app["data"]["price_overview"] if app["data"] else {}
        rows.append(
            {
                "app_id": app_id,
                "currency": price.get("currency", ""),
                "full_price_cents": price.get("initial", 0),
                "price_cents": price.get("final", 0),
                "discount_pct": price.get("discount_percent", 0),
            }
        )
    return rows


def collect(folder: Path = OUT_DIR, now: datetime | None = None) -> bool:
    url = URL + ",".join(map(str, GAMES))
    return save_daily(
        folder, "Steam prices", lambda: fetch_parsed(url, parse_prices, "Steam prices"), now
    )


def main() -> int:
    setup_logging("steam_prices")
    try:
        collect(Path(sys.argv[1]) if len(sys.argv) > 1 else OUT_DIR)
    except (OSError, ValueError) as error:
        log.error("Steam prices: gave up: %s", error)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
