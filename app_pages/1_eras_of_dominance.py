import plotly.express as px
import streamlit as st

from f1_performance_reliability_analytics_1950_2026.data_loader import (
    load_constructor_standings,
    load_results,
)

st.title(" Eras of Dominance (1950–2026)")
st.caption(
    "How technical regulation resets reshape constructor dynasties and driver win rates."
)

results = load_results()
standings = load_constructor_standings()


era_order = [
    "1950–1965: Classic Era",
    "1966–1982: Cosworth & Early Aero",
    "1983–1994: Turbo & Electronics",
    "1995–2005: V10 Era",
    "2006–2013: V8 Era",
    "2014–2021: Turbo-Hybrid Era",
    "2022–2025: Ground Effect",
    "2026+: New Regs Era",
]
available_eras = [e for e in era_order if e in results["era"].unique()]

with st.sidebar:
    st.header("Filters")
    selected_eras = st.multiselect(
        "Regulation Eras",
        options=available_eras,
        default=available_eras[-4:],
    )
    top_n_teams = st.slider(
        "Top Constructors in Bump Chart", min_value=3, max_value=10, value=6
    )

if not selected_eras:
    st.warning("Select at least one regulation era from the sidebar.")
    st.stop()

res_filt = results[results["era"].isin(selected_eras)].copy()
std_filt = standings[standings["era"].isin(selected_eras)].copy()


total_races = res_filt["raceId"].nunique()
total_seasons = res_filt["year"].nunique()


team_stats = (
    res_filt.groupby("constructor_name", observed=True)
    .agg(wins=("is_win", "sum"), races=("raceId", "nunique"))
    .query("races >= 20")
)
team_stats["win_rate"] = (team_stats["wins"] / team_stats["races"]) * 100
top_team = team_stats["win_rate"].idxmax() if not team_stats.empty else "N/A"
top_team_rate = team_stats["win_rate"].max() if not team_stats.empty else 0.0


driver_stats = (
    res_filt.groupby("driver_name", observed=True)
    .agg(wins=("is_win", "sum"), starts=("raceId", "nunique"))
    .query("starts >= 20")
)
driver_stats["win_rate"] = (driver_stats["wins"] / driver_stats["starts"]) * 100
top_driver = driver_stats["win_rate"].idxmax() if not driver_stats.empty else "N/A"
top_driver_rate = driver_stats["win_rate"].max() if not driver_stats.empty else 0.0

k1, k2, k3, k4 = st.columns(4)
k1.metric("Grands Prix", f"{total_races:,}")
k2.metric("Seasons", f"{total_seasons}")
k3.metric("Top Constructor Win Rate", f"{top_team_rate:.1f}%", top_team)
k4.metric("Top Driver Win Rate", f"{top_driver_rate:.1f}%", top_driver)

st.divider()


st.subheader("Constructor Championship Rank Over Time")

top_constructors = (
    std_filt.groupby("constructor_name", observed=True)["points"]
    .sum()
    .nlargest(top_n_teams)
    .index
)
bump_df = std_filt[std_filt["constructor_name"].isin(top_constructors)].copy()

fig_bump = px.line(
    bump_df,
    x="year",
    y="position",
    color="constructor_name",
    markers=True,
    hover_data=["points", "wins", "era"],
    labels={
        "year": "Season",
        "position": "Championship Rank",
        "constructor_name": "Constructor",
    },
)
fig_bump.update_yaxes(
    autorange="reversed", dtick=1, title="Final Championship Position"
)
fig_bump.update_layout(
    hovermode="x unified",
    legend={"orientation": "h", "yanchor": "bottom", "y": 1.02, "xanchor": "right", "x": 1},
    margin={"l": 20, "r": 20, "t": 40, "b": 20},
)
st.plotly_chart(fig_bump, width="stretch")


st.subheader("Constructor Win Share (%) by Regulation Era")

era_totals = (
    res_filt.groupby("era", observed=True)["raceId"].nunique().rename("era_races")
)
era_wins = (
    res_filt[res_filt["is_win"]]
    .groupby(["era", "constructor_name"], observed=True)["raceId"]
    .nunique()
    .reset_index(name="wins")
    .merge(era_totals, on="era")
)
era_wins["win_share_pct"] = (era_wins["wins"] / era_wins["era_races"]) * 100


top_per_era = (
    era_wins.sort_values(["era", "win_share_pct"], ascending=[True, False])
    .groupby("era", observed=True)
    .head(5)
)

fig_era = px.bar(
    top_per_era,
    x="win_share_pct",
    y="constructor_name",
    color="constructor_name",
    facet_col="era",
    facet_col_wrap=2,
    orientation="h",
    text=top_per_era["win_share_pct"].map("{:.1f}%".format),
    labels={"win_share_pct": "Share of Era Wins (%)", "constructor_name": ""},
)
fig_era.update_yaxes(matches=None, showticklabels=True)
fig_era.update_layout(showlegend=False, height=350 * ((len(selected_eras) + 1) // 2))
st.plotly_chart(fig_era, width="stretch")
