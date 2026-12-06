import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from f1_performance_reliability_analytics_1950_2026.data_loader import (
    load_lap_times,
    load_pit_stops,
    load_results,
)

st.title("⏱️ Pit Wall: Strategy & Pace (2011–2026)")
st.caption(
    "Constructor pit-lane execution and lap-by-lap race pace with pit-window overlays."
)

results = load_results()
pit_stops = load_pit_stops()
lap_times = load_lap_times()


available_years = sorted(pit_stops["year"].dropna().astype(int).unique(), reverse=True)

with st.sidebar:
    st.header("Filters")
    selected_year = st.selectbox("Season", options=available_years, index=0)

    normal_stops_only = st.toggle(
        "Normal Pit Stops Only (10s–60s)",
        value=True,
        help="Excludes red-flag delays and major garage repairs so constructor box plots stay readable.",
    )

    season_races = (
        results[results["year"] == selected_year][["raceId", "round", "race_name"]]
        .drop_duplicates()
        .sort_values("round")
    )
    race_options = {
        f"R{int(row['round']):02d} — {row['race_name']}": int(row["raceId"])
        for _, row in season_races.iterrows()
    }

    selected_race_label = st.selectbox(
        "Grand Prix (Lap Pace Explorer)",
        options=list(race_options.keys()),
        index=0,
    )
    selected_race_id = race_options[selected_race_label]

    trim_outliers = st.toggle(
        "Trim Safety Car / Slow Lap Outliers",
        value=True,
        help="Caps laps slower than 115% of the race median so green-flag racing pace is easier to compare.",
    )


season_pits = pit_stops[pit_stops["year"] == selected_year].copy()
if normal_stops_only:
    season_pits = season_pits[season_pits["is_normal_stop"]]

if season_pits.empty:
    st.warning("No pit stop data available for the selected filters.")
    st.stop()


total_stops = len(season_pits)
median_pit_sec = season_pits["duration_sec"].median()

crew_medians = (
    season_pits.groupby("constructor_name", observed=True)["duration_sec"]
    .agg(["median", "count"])
    .query("count >= 10")
)
if not crew_medians.empty:
    fastest_crew = crew_medians["median"].idxmin()
    fastest_crew_time = f"{crew_medians['median'].min():.2f}s"
else:
    fastest_crew, fastest_crew_time = "N/A", "N/A"

race_pit_counts = season_pits.groupby("raceId")["stop"].count().mean()

k1, k2, k3, k4 = st.columns(4)
k1.metric(f"{selected_year} Pit Stops", f"{total_stops:,}")
k2.metric("Median Pit-Lane Time", f"{median_pit_sec:.2f}s")
k3.metric("Fastest Crew (Median)", fastest_crew_time, fastest_crew)
k4.metric("Avg. Stops per Grand Prix", f"{race_pit_counts:.1f}")

st.divider()


st.subheader(f"Constructor Pit-Lane Time Distribution ({selected_year})")
st.caption(
    "Note: Ergast records total pit-lane time (entry to exit, ~20–25s), not stationary tire-change time (~2.5s)."
)

team_order = (
    season_pits.groupby("constructor_name", observed=True)["duration_sec"]
    .median()
    .sort_values()
    .index.tolist()
)

fig_box = px.box(
    season_pits,
    x="constructor_name",
    y="duration_sec",
    color="constructor_name",
    category_orders={"constructor_name": team_order},
    points="outliers",
    hover_data=["driver_name", "race_name", "lap", "stop"],
    labels={
        "constructor_name": "Constructor (Sorted Fastest to Slowest Median)",
        "duration_sec": "Pit-Lane Duration (Seconds)",
    },
)
fig_box.update_layout(
    showlegend=False,
    height=440,
    margin={"l": 20, "r": 20, "t": 20, "b": 20},
)
st.plotly_chart(fig_box, width="stretch")

st.divider()


st.subheader(f"Lap-by-Lap Pace & Pit Windows — {selected_race_label} ({selected_year})")

race_results = results[results["raceId"] == selected_race_id][
    ["driverId", "driver_name", "code", "constructor_name", "positionOrder"]
].sort_values("positionOrder")
race_laps = lap_times[lap_times["raceId"] == selected_race_id].merge(
    race_results, on="driverId", how="inner"
)

if race_laps.empty:
    st.info("No lap-by-lap timing data available for this Grand Prix.")
    st.stop()

driver_list = race_results["driver_name"].tolist()
default_drivers = driver_list[:4]  # Default to top 4 finishers

selected_drivers = st.multiselect(
    "Compare Drivers",
    options=driver_list,
    default=default_drivers,
)

if not selected_drivers:
    st.info("Select at least one driver above to plot lap-by-lap pace.")
    st.stop()

laps_plot = race_laps[race_laps["driver_name"].isin(selected_drivers)].copy()

if trim_outliers:
    median_lap = laps_plot["lap_time_sec"].median()
    laps_plot = laps_plot[laps_plot["lap_time_sec"] <= median_lap * 1.15]

fig_pace = px.line(
    laps_plot,
    x="lap",
    y="lap_time_sec",
    color="driver_name",
    hover_data=["position", "constructor_name"],
    labels={
        "lap": "Lap Number",
        "lap_time_sec": "Lap Time (Seconds)",
        "driver_name": "Driver",
        "position": "Track Position",
    },
)


race_pits = pit_stops[
    (pit_stops["raceId"] == selected_race_id)
    & (pit_stops["driver_name"].isin(selected_drivers))
][["driverId", "driver_name", "lap", "stop", "duration_sec"]]

pit_markers = race_pits.merge(
    laps_plot[["driverId", "lap", "lap_time_sec"]],
    on=["driverId", "lap"],
    how="inner",
)

if not pit_markers.empty:
    fig_pace.add_trace(
        go.Scatter(
            x=pit_markers["lap"],
            y=pit_markers["lap_time_sec"],
            mode="markers",
            name="Pit Stop Lap",
            marker={
                "symbol": "diamond",
                "size": 10,
                "color": "black",
                "line": {"color": "white", "width": 1.5},
            },
            customdata=pit_markers[["driver_name", "stop", "duration_sec"]],
            hovertemplate=(
                "<b>%{customdata[0]} — Pit Stop #%{customdata[1]}</b><br>"
                "Lap: %{x}<br>"
                "Pit-Lane Time: %{customdata[2]:.2f}s<extra></extra>"
            ),
        )
    )

fig_pace.update_layout(
    hovermode="x unified",
    height=480,
    legend={"orientation": "h", "yanchor": "bottom", "y": 1.02, "xanchor": "right", "x": 1},
    margin={"l": 20, "r": 20, "t": 40, "b": 20},
)
st.plotly_chart(fig_pace, width="stretch")
