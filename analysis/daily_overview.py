"""Draw docs/daily_overview.png: review mood since launch, and recent players, per game.

python analysis/daily_overview.py
"""

import math
import sys
from datetime import timedelta
from pathlib import Path

import matplotlib as mpl
import psycopg

mpl.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter, MaxNLocator, PercentFormatter

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "loaders"))
from db import dsn

OUT = ROOT / "docs" / "daily_overview.png"
SURFACE, INK, MUTED, GRID = "#ffffff", "#191919", "#666666", "#e6e6e6"
BLUE = "#257de0"
MIN_REVIEWS = 50  # a week with fewer says little about mood

MOOD = """
SELECT date_trunc('week', date_day)::date AS week,
       sum(positive_reviews)::float / sum(reviews) AS share
FROM marts.fct_reviews_daily WHERE app_id = %s
GROUP BY week HAVING sum(reviews) >= %s ORDER BY week
"""
PLAYERS = """
SELECT captured_hour, player_count FROM staging.stg_steam_players
WHERE app_id = %s AND captured_hour > now() - interval '14 days' ORDER BY captured_hour
"""
GAMES = """
SELECT app_id, game FROM marts.dim_game
WHERE app_id IN (SELECT app_id FROM marts.fct_reviews_daily)
    AND app_id <> 570  -- its reviews are not saved from launch
ORDER BY released_on
"""


def compact(value: float, _=None) -> str:
    return f"{value / 1000:g}K" if value >= 1000 else f"{value:g}"


def broken_at_gaps(rows: list[tuple]) -> tuple[list, list]:
    """Insert a break where hours are missing, so the line never invents data."""
    times, counts = [], []
    for hour, count in rows:
        if times and times[-1] and hour - times[-1] > timedelta(hours=1):
            times.append(times[-1] + timedelta(hours=1))
            counts.append(float("nan"))
        times.append(hour)
        counts.append(count)
    return times, counts


def style(axis: plt.Axes) -> None:
    axis.set_facecolor(SURFACE)
    axis.grid(axis="y", color=GRID, linewidth=1)
    axis.set_axisbelow(True)
    axis.spines[["top", "right", "left"]].set_visible(False)
    axis.spines["bottom"].set_color(GRID)
    axis.tick_params(colors=MUTED, length=0, labelsize=9)


def main() -> int:
    plt.rcParams["font.family"] = ["Segoe UI", "DejaVu Sans"]
    with psycopg.connect(dsn()) as db:
        games = db.execute(GAMES).fetchall()
        if not games:
            print("No reviews loaded yet, so there is nothing to draw.")
            return 0
        figure, grid = plt.subplots(
            len(games),
            2,
            figsize=(11, 2.1 * len(games) + 1.3),
            facecolor=SURFACE,
            squeeze=False,
            sharex="col",
            gridspec_kw={"width_ratios": [2, 1]},
        )
        for (app_id, game), (mood_axis, player_axis) in zip(games, grid, strict=True):
            style(mood_axis)
            style(player_axis)
            mood = db.execute(MOOD, (app_id, MIN_REVIEWS)).fetchall()
            if mood:
                weeks, shares = zip(*mood, strict=True)
                mood_axis.plot(weeks, shares, color=BLUE, linewidth=2, solid_capstyle="round")
                mood_axis.plot(weeks[-1], shares[-1], "o", color=BLUE, ms=8, mec=SURFACE, mew=2)
                mood_axis.annotate(
                    f"{shares[-1]:.0%}",
                    (weeks[-1], shares[-1]),
                    xytext=(9, 0),
                    textcoords="offset points",
                    va="center",
                    color=INK,
                    fontsize=10,
                )
            mood_axis.set_ylim(0, 1)
            mood_axis.set_yticks([0, 0.5, 1])
            mood_axis.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
            mood_axis.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
            mood_axis.set_title(game, loc="left", color=INK, fontsize=11, fontweight="bold")

            player_axis.set_title("Players online", loc="left", color=MUTED, fontsize=10)
            hours, counts = broken_at_gaps(db.execute(PLAYERS, (app_id,)).fetchall())
            player_axis.plot(hours, counts, color=BLUE, linewidth=2, marker="o", ms=4)
            top = max((count for count in counts if not math.isnan(count)), default=1)
            player_axis.set_ylim(0, top * 1.15)
            player_axis.yaxis.set_major_locator(MaxNLocator(3))
            player_axis.yaxis.set_major_formatter(FuncFormatter(compact))
            locator = mdates.AutoDateLocator(maxticks=4)
            player_axis.xaxis.set_major_locator(locator)
            player_axis.xaxis.set_major_formatter(mdates.ConciseDateFormatter(locator))
    text = {"ha": "left", "va": "top"}
    height = figure.get_figheight()
    left = 0.055
    figure.text(left, 1 - 0.12 / height, "Review mood and players", color=INK, fontsize=16, **text)
    figure.text(
        left,
        1 - 0.52 / height,
        f"Left: share of each week's Steam reviews that recommend the game (weeks with "
        f"{MIN_REVIEWS}+ reviews).\nRight: Steam players online, hourly, UTC, last 14 days; "
        "gaps are hours nobody collected.",
        color=MUTED,
        fontsize=10,
        **text,
    )
    figure.subplots_adjust(
        left=left, right=0.98, top=1 - 1.45 / height, bottom=0.55 / height, hspace=0.42, wspace=0.16
    )
    OUT.parent.mkdir(exist_ok=True)
    figure.savefig(OUT, dpi=150, facecolor=SURFACE)
    print(f"Saved {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
