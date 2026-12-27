"""GameScope dashboard: which Tekken 8 balance patches worked?

streamlit run dashboard/app.py
"""

from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

TABLES = Path(__file__).resolve().parent / "tables"
REPO = "https://github.com/yush08/GameScope"
BLUE, GRAY = "#257de0", "#949494"  # readable on both the light and the dark theme
RESULT = {
    "worked": "Worked",
    "backfired": "Backfired",
    "no clear effect": "No clear effect",
}
# Judged by hand in docs/tekken_ranking.md, from the fake-date check and what else changed.
EVIDENCE = {"1.04": "Strong", "1.09.01": "Fair", "2.00.02": "Weak", "2.03.01": "Weak"}
KIND = {"buff": "Buffed", "nerf": "Nerfed", "mixed": "Mixed changes", "none": "Not changed"}
POINTS = "%+.1f"


@st.cache_data
def load(saved_at: float) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Read the tables. `saved_at` makes the cache reload them after a new export."""
    text = {"version": str}  # so that 1.10 doesn't become 1.1
    verdicts = pd.read_csv(TABLES / "patch_verdict.csv", dtype=text, parse_dates=["released_on"])
    impact = pd.read_csv(TABLES / "patch_impact.csv", dtype=text, parse_dates=["released_on"])
    daily = pd.read_csv(TABLES / "character_daily.csv", dtype=text, parse_dates=["date_day"])

    verdicts["targeted"] = verdicts["buffs"] + verdicts["nerfs"]
    for column in ("intended_effect", "effect_low", "effect_high", "fake_date_effect"):
        verdicts[column] *= 100
    verdicts["result"] = verdicts["verdict"].map(RESULT)
    verdicts["evidence"] = verdicts["version"].map(EVIDENCE).fillna("")
    verdicts["moved"] = [
        f"{moved} of {of}"
        for moved, of in zip(verdicts["moved_as_intended"], verdicts["targeted"], strict=True)
    ]

    shares = ["effect", "effect_low", "effect_high", "drift_before"]
    impact[[*shares, "win_rate_before", "win_rate_after"]] *= 100
    impact["pick_change"] = (impact["pick_share_after"] / impact["pick_share_before"] - 1) * 100
    impact["kind"] = impact["change_type"].map(KIND)
    impact["summary"] = impact["summary"].fillna("No balance changes")
    daily["win_rate"] = daily["wins"] / daily["games"] * 100
    return verdicts, impact, daily


def intervals(
    data: pd.DataFrame, label: str, effect: str, color: alt.Color, tooltip: list, title: str
) -> alt.LayerChart:
    """Dots with 95% intervals, one row per label, in the order given."""
    order = data[label].tolist()
    y = alt.Y(
        f"{label}:N",
        sort=order,
        title=None,
        scale=alt.Scale(paddingOuter=0.6),
        axis=alt.Axis(labelLimit=220, ticks=False, domain=False),
    )
    base = alt.Chart(data).encode(y=y, color=color, tooltip=tooltip)
    axis = alt.Axis(
        grid=True,
        tickCount=7,
        labelFlush=False,
        labelExpr="datum.value ? format(datum.value, '+~') : '0'",
    )
    lines = base.mark_rule(strokeWidth=2).encode(
        x=alt.X("effect_low:Q", title=title, axis=axis), x2="effect_high:Q"
    )
    dots = base.mark_circle(size=90, opacity=1).encode(x=f"{effect}:Q")
    zero = alt.Chart(pd.DataFrame({"x": [0]})).mark_rule(color=GRAY).encode(x="x:Q")
    return alt.layer(zero, lines, dots)


def show_ranking(verdicts: pd.DataFrame) -> None:
    st.subheader("The ranking")
    st.write(
        "Buffed characters should win more after a patch, and nerfed ones less. The dot shows how far "
        "a patch moved them in that direction, on average, compared with characters it left alone. "
        "If the whole line is right of zero, the patch worked."
    )
    data = verdicts.assign(
        label=[f"{v}  ({n} characters)" for v, n in zip(verdicts["version"], verdicts["targeted"])]
    )
    color = alt.Color(
        "result:N",
        scale=alt.Scale(domain=list(RESULT.values()), range=[BLUE, "#d1495b", GRAY]),
        legend=None,
    )
    tooltip = [
        alt.Tooltip("version:N", title="Patch"),
        alt.Tooltip("untouched_characters:Q", title="Characters left alone"),
        alt.Tooltip("released_on:T", title="Released", format="%b %d, %Y"),
        alt.Tooltip("result:N", title="Result"),
        alt.Tooltip("intended_effect:Q", title="Effect, points", format="+.2f"),
        alt.Tooltip("effect_low:Q", title="95% range, from", format="+.2f"),
        alt.Tooltip("effect_high:Q", title="95% range, to", format="+.2f"),
        alt.Tooltip("fake_date_effect:Q", title="At a fake date", format="+.2f"),
    ]
    chart = intervals(
        data, "label", "intended_effect", color, tooltip, "Move in the intended direction, points"
    )
    st.altair_chart(chart.properties(height=36 * len(data) + 40), width="stretch")
    st.caption("Blue: worked. Gray: no clear effect. Lines show 95% ranges. Points are win-rate %.")
    st.dataframe(
        verdicts[
            ["version", "released_on", "result", "evidence", "intended_effect", "fake_date_effect"]
            + ["moved"]
        ],
        hide_index=True,
        width="stretch",
        column_config={
            "version": "Patch",
            "released_on": st.column_config.DateColumn("Released", format="MMM D, YYYY"),
            "result": "Result",
            "evidence": st.column_config.TextColumn(
                "Evidence", help="Our own judgement for patches that worked. See the report."
            ),
            "intended_effect": st.column_config.NumberColumn("Effect, points", format="%+.2f"),
            "fake_date_effect": st.column_config.NumberColumn(
                "At a fake date",
                format="%+.2f",
                help="The same test a week before the real patch. It should be close to zero.",
            ),
            "moved": "Moved as intended",
        },
    )


def show_patch(impact: pd.DataFrame) -> str:
    st.subheader("Inside one patch")
    versions = impact["version"].unique().tolist()
    released = impact.groupby("version")["released_on"].first()
    version = st.selectbox(
        "Patch",
        versions,
        index=versions.index("1.04") if "1.04" in versions else 0,
        format_func=lambda v: f"{v}, {released[v]:%b} {released[v].day}, {released[v].year}",
        key="patch",
    )
    data = impact[impact["version"] == version]
    everyone = st.toggle("Include characters the patch didn't change", key="everyone")
    if not everyone:
        data = data[data["change_type"] != "none"]
    data = data.sort_values("effect", ascending=False).assign(
        label=lambda rows: [
            name if kind == "none" else f"{name} ({kind})"
            for name, kind in zip(rows["character"], rows["change_type"], strict=True)
        ],
        targeted=lambda rows: rows["change_type"] != "none",
    )
    color = alt.Color(
        "targeted:N", scale=alt.Scale(domain=[True, False], range=[BLUE, GRAY]), legend=None
    )
    tooltip = [
        alt.Tooltip("character:N", title="Character"),
        alt.Tooltip("kind:N", title="In this patch"),
        alt.Tooltip("summary:N", title="Changes"),
        alt.Tooltip("effect:Q", title="Effect, points", format="+.1f"),
        alt.Tooltip("effect_low:Q", title="95% range, from", format="+.1f"),
        alt.Tooltip("effect_high:Q", title="95% range, to", format="+.1f"),
        alt.Tooltip("drift_before:Q", title="Drift before the patch", format="+.1f"),
        alt.Tooltip("pick_change:Q", title="Pick rate change, %", format="+.0f"),
    ]
    chart = intervals(data, "label", "effect", color, tooltip, "Change in win rate, points")
    st.altair_chart(chart.properties(height=24 * len(data) + 50), width="stretch")
    st.caption(
        "14 days after against 14 days before, compared with the characters the patch didn't change. "
        "If a line crosses zero, the change could be chance. Hover over a dot to see how much the "
        "character was already drifting in the week before; a similar number means the patch may not "
        "be the cause."
    )
    with st.expander("See the numbers"):
        st.dataframe(
            data[
                ["character", "kind", "summary", "win_rate_before", "win_rate_after", "effect"]
                + ["effect_low", "effect_high", "drift_before", "pick_change"]
            ],
            hide_index=True,
            width="stretch",
            column_config={
                "character": "Character",
                "kind": "In this patch",
                "summary": "Changes",
                "win_rate_before": st.column_config.NumberColumn("Win % before", format="%.1f"),
                "win_rate_after": st.column_config.NumberColumn("Win % after", format="%.1f"),
                "effect": st.column_config.NumberColumn("Effect, points", format=POINTS),
                "effect_low": st.column_config.NumberColumn("From", format=POINTS),
                "effect_high": st.column_config.NumberColumn("To", format=POINTS),
                "drift_before": st.column_config.NumberColumn(
                    "Drift before",
                    format=POINTS,
                    help="The same measure at a fake patch date a week before the real one.",
                ),
                "pick_change": st.column_config.NumberColumn("Pick rate change, %", format="%+.0f"),
            },
        )
    return version


def show_character(version: str, impact: pd.DataFrame, daily: pd.DataFrame) -> None:
    st.subheader("One character, day by day")
    rows = impact[impact["version"] == version]
    biggest = rows[rows["change_type"] != "none"]["effect"].abs().idxmax()
    names = sorted(rows["character"])
    name = st.selectbox(
        "Character",
        names,
        index=names.index(rows.loc[biggest, "character"]),
        key=f"character_{version}",
    )
    row = rows[rows["character"] == name].iloc[0]
    left, middle, right = st.columns(3)
    left.metric("Win rate before", f"{row['win_rate_before']:.1f}%")
    middle.metric(
        "Win rate after",
        f"{row['win_rate_after']:.1f}%",
        f"{row['win_rate_after'] - row['win_rate_before']:+.1f} points",
        delta_color="off",
    )
    right.metric(
        "Share of picks after",
        f"{row['pick_share_after']:.1%}",
        f"{row['pick_change']:+.0f}%",
        delta_color="off",
    )
    st.write(f"**{row['kind']}** in {version}: {row['summary'][0].lower()}{row['summary'][1:]}.")

    data = daily[(daily["version"] == version) & (daily["character"] == name)]
    data = data[data["games"] >= data["games"].median() / 2]  # the first and last days are partial
    line = (
        alt.Chart(data)
        .mark_line(color=BLUE, strokeWidth=2, point=alt.OverlayMarkDef(color=BLUE, size=45))
        .encode(
            x=alt.X("date_day:T", title=None, axis=alt.Axis(format="%b %d", grid=False)),
            y=alt.Y("win_rate:Q", title="Win rate, %", scale=alt.Scale(zero=False, padding=12)),
            tooltip=[
                alt.Tooltip("date_day:T", title="Day (UTC)", format="%b %d, %Y"),
                alt.Tooltip("win_rate:Q", title="Win rate, %", format=".1f"),
                alt.Tooltip("games:Q", title="Sampled matches", format=","),
            ],
        )
    )
    release = pd.DataFrame({"day": [row["released_on"]], "text": [f"Patch {version}"]})
    rule = alt.Chart(release).mark_rule(color=GRAY, strokeDash=[4, 4]).encode(x="day:T")
    note = (
        alt.Chart(release)
        .mark_text(align="left", dx=6, color=GRAY)
        .encode(x="day:T", y=alt.value(8), text="text:N")
    )
    st.altair_chart(alt.layer(rule, note, line).properties(height=280), width="stretch")
    st.caption(
        "Plain daily win rate, not adjusted for skill, so it can differ slightly from the figures "
        "above. Days with few matches are left out."
    )


def main() -> None:
    st.set_page_config(page_title="GameScope: Tekken 8 patches", page_icon="🎮")
    verdicts, impact, daily = load(max(file.stat().st_mtime for file in TABLES.glob("*.csv")))
    worked = int((verdicts["verdict"] == "worked").sum())
    matches = impact[["games_before", "games_after"]].to_numpy().sum() / 2

    st.title("Which Tekken 8 balance patches worked?")
    st.write(
        f"**{worked} of {len(verdicts)} moved win rates the way they were meant to, but only 1.04 with "
        f"strong evidence.** GameScope compared {matches / 1e6:.0f} million sampled ranked matches "
        "from the two weeks before and after each patch."
    )
    show_ranking(verdicts)
    st.divider()
    version = show_patch(impact)
    st.divider()
    show_character(version, impact, daily)
    st.divider()
    st.caption(
        f"[Full report and limits]({REPO}/blob/main/docs/tekken_ranking.md) · [Code]({REPO}) · "
        "Match data from [Wavu Wank](https://wank.wavu.wiki). Not affiliated with or endorsed by "
        "Bandai Namco."
    )


main()
