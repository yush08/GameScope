"""Draw docs/tekken_<version>.png for every analysed patch: each character's change in win rate.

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


def draw(version: str, rows: list[tuple]) -> Path:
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
    title = f"Tekken 8 patch {version}: change in win rate"
    figure.text(0.03, 1 - 0.12 / height, title, color=INK, fontsize=15, **text)
    figure.text(
        0.03,
        1 - 0.5 / height,
        "14 days after against 14 days before, relative to the characters the patch did not "
        "target.\nBlue: targeted by the patch. Gray: not targeted. Lines show 95% intervals.",
        color=MUTED,
        fontsize=10,
        **text,
    )
    figure.subplots_adjust(left=0.2, right=0.97, top=1 - 1.05 / height, bottom=0.55 / height)
    out = ROOT / "docs" / f"tekken_{version}.png"
    out.parent.mkdir(exist_ok=True)
    figure.savefig(out, dpi=150, facecolor=SURFACE)
    plt.close(figure)
    return out


def main() -> int:
    plt.rcParams["font.family"] = ["Segoe UI", "DejaVu Sans"]
    with psycopg.connect(dsn()) as db:
        versions = db.execute("SELECT DISTINCT version FROM marts.mart_patch_impact ORDER BY 1")
        for (version,) in versions.fetchall():
            out = draw(version, db.execute(EFFECTS, (version,)).fetchall())
            print(f"Saved {out.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
