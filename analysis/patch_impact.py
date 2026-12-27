"""Draw docs/tekken_ranking.png, which compares the patches, and docs/tekken_<version>.png for
each patch: every character's change in win rate. Dota 2 has too many heroes for that, so
docs/dota_<version>.png shows only the ones the patch changed.

python analysis/patch_impact.py
"""

import sys
from pathlib import Path

import matplotlib as mpl
import psycopg

mpl.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "loaders"))
from db import dsn

SURFACE, INK, MUTED, GRID = "#ffffff", "#191919", "#666666", "#e6e6e6"
BLUE, GRAY = "#257de0", "#b3b3b3"

EFFECTS = """
SELECT character, change_type, effect * 100, effect_low * 100, effect_high * 100
FROM marts.mart_patch_impact WHERE version = %s ORDER BY effect
"""

DOTA_EFFECTS = """
SELECT character, change_type, effect * 100, effect_low * 100, effect_high * 100
FROM marts.mart_dota_patch_impact WHERE version = %s AND change_type <> 'none' ORDER BY effect
"""

VERDICTS = """
SELECT patch.version, patch.buffs + patch.nerfs, patch.intended_effect * 100, patch.effect_low * 100,
    patch.effect_high * 100, fake.intended_effect * 100, patch.verdict
FROM marts.mart_patch_verdict AS patch
INNER JOIN marts.mart_patch_verdict_placebo AS fake USING (version)
ORDER BY patch.intended_effect
"""


def draw_ranking(rows: list[tuple]) -> Path:
    figure, axis = plt.subplots(figsize=(8, 5.2), facecolor=SURFACE)
    axis.set_facecolor(SURFACE)
    axis.grid(axis="x", color=GRID, linewidth=1)
    axis.set_axisbelow(True)
    axis.axvline(0, color=MUTED, linewidth=1)
    for y, (_, _, effect, low, high, fake, verdict) in enumerate(rows):
        color = GRAY if verdict == "no clear effect" else BLUE
        axis.plot([low, high], [y, y], color=color, linewidth=2, solid_capstyle="round")
        axis.plot(effect, y, "o", color=color, ms=9, mec=SURFACE, mew=1.5)
        axis.plot(fake, y - 0.28, "D", color=SURFACE, ms=5, mec=MUTED, mew=1.2)
    names = [f"{version}  ({targeted} characters)" for version, targeted, *_ in rows]
    axis.set_yticks(range(len(rows)), names)
    axis.set_ylim(-0.7, len(rows) - 0.4)
    axis.xaxis.set_major_formatter(lambda value, _: f"{value:+g}" if value else "0")
    axis.set_xlabel(
        "Average move in the intended direction, percentage points of win rate",
        color=MUTED,
        fontsize=10,
    )
    axis.tick_params(axis="x", colors=MUTED, length=0, labelsize=9)
    axis.tick_params(axis="y", colors=INK, length=0, labelsize=10)
    axis.spines[:].set_visible(False)
    title = "Which Tekken 8 balance patches moved win rates as intended?"
    figure.text(0.03, 0.975, title, color=INK, fontsize=15, ha="left", va="top")
    figure.text(
        0.03,
        0.905,
        "Buffed characters should rise and nerfed ones fall, compared with untouched characters.\n"
        "Blue: clear effect. Gray: no clear effect. Lines show 95% intervals.\n"
        "Hollow diamonds: the same test at a fake patch date a week earlier.",
        color=MUTED,
        fontsize=10,
        ha="left",
        va="top",
    )
    figure.subplots_adjust(left=0.24, right=0.97, top=0.75, bottom=0.11)
    out = ROOT / "docs" / "tekken_ranking.png"
    out.parent.mkdir(exist_ok=True)
    figure.savefig(out, dpi=150, facecolor=SURFACE)
    plt.close(figure)
    return out


def draw(game: str, version: str, rows: list[tuple]) -> Path:
    height = 0.215 * len(rows) + 1.75
    figure, axis = plt.subplots(figsize=(8, height), facecolor=SURFACE)
    axis.set_facecolor(SURFACE)
    axis.grid(axis="x", color=GRID, linewidth=1)
    axis.set_axisbelow(True)
    axis.axvline(0, color=MUTED, linewidth=1)
    for y, (_, change_type, effect, low, high) in enumerate(rows):
        color = GRAY if change_type == "none" else BLUE
        axis.plot([low, high], [y, y], color=color, linewidth=2, solid_capstyle="round")
        axis.plot(effect, y, "o", color=color, ms=8, mec=SURFACE, mew=1.5)
    names = [name if kind == "none" else f"{name} ({kind})" for name, kind, *_ in rows]
    axis.set_yticks(range(len(rows)), names)
    for label, (_, kind, *_) in zip(axis.get_yticklabels(), rows, strict=True):
        label.set_color(MUTED if kind == "none" else INK)
        label.set_fontweight("normal" if kind == "none" else "bold")
    axis.set_ylim(-0.8, len(rows) - 0.2)
    axis.xaxis.set_major_formatter(lambda value, _: f"{value:+g}" if value else "0")
    axis.set_xlabel("Change in win rate, percentage points", color=MUTED, fontsize=10)
    axis.tick_params(axis="x", colors=MUTED, length=0, labelsize=9)
    axis.tick_params(axis="y", length=0, labelsize=9)
    axis.spines[:].set_visible(False)

    text = {"ha": "left", "va": "top"}
    title = f"{game} patch {version}: change in win rate"
    if any(kind == "none" for _, kind, *_ in rows):
        key = (
            "characters the patch did not target.\nBlue: targeted by the patch. Gray: not targeted."
        )
    else:
        key = "heroes the patch did not change.\nOnly changed heroes are shown."
    figure.text(0.03, 1 - 0.12 / height, title, color=INK, fontsize=15, **text)
    figure.text(
        0.03,
        1 - 0.5 / height,
        f"14 days after against 14 days before, relative to the {key} Lines show 95% intervals.",
        color=MUTED,
        fontsize=10,
        **text,
    )
    figure.subplots_adjust(left=0.24, right=0.97, top=1 - 1.05 / height, bottom=0.55 / height)
    out = ROOT / "docs" / f"{game.split()[0].lower()}_{version}.png"
    out.parent.mkdir(exist_ok=True)
    figure.savefig(out, dpi=150, facecolor=SURFACE)
    plt.close(figure)
    return out


def main() -> int:
    plt.rcParams["font.family"] = ["Segoe UI", "DejaVu Sans"]
    with psycopg.connect(dsn()) as db:
        ranking = db.execute(VERDICTS).fetchall()
        if ranking:
            print(f"Saved {draw_ranking(ranking).relative_to(ROOT)}")
        versions = db.execute("SELECT DISTINCT version FROM marts.mart_patch_impact ORDER BY 1")
        for (version,) in versions.fetchall():
            out = draw("Tekken 8", version, db.execute(EFFECTS, (version,)).fetchall())
            print(f"Saved {out.relative_to(ROOT)}")
        versions = db.execute(
            "SELECT DISTINCT version FROM marts.mart_dota_patch_impact ORDER BY 1"
        )
        for (version,) in versions.fetchall():
            out = draw("Dota 2", version, db.execute(DOTA_EFFECTS, (version,)).fetchall())
            print(f"Saved {out.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
