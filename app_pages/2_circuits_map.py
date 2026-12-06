import plotly.express as px
import streamlit as st

from f1_performance_reliability_analytics_1950_2026.data_loader import load_results

st.title("Circuit & Geography Explorer")
st.caption(
    "Global footprint of Formula 1 venues and how track layout dictates qualifying dominance."
)

results = load_results()


min_year, max_year = int(results["year"].min()), int(results["year"].max())

with st.sidebar:
    st.header("Filters")
    year_range = st.slider(
        "Season Range",
        min_value=min_year,
        max_value=max_year,
        value=(1980, max_year),
    )
    min_races = st.slider(
        "Min. Grands Prix Hosted (Scatter Plot)",
        min_value=1,
        max_value=30,
        value=10,
        help="Filters out one-off circuits so Pole-to-Win percentages remain statistically meaningful.",
    )

df = results[results["year"].between(year_range[0], year_range[1])].copy()

if df.empty:
    st.warning("No race data available for the selected year range.")
    st.stop()


circuit_base = (
    df.groupby(
        ["circuitId", "circuit_name", "location", "country", "lat", "lng"],
        observed=True,
    )
    .agg(
        races_hosted=("raceId", "nunique"),
        first_year=("year", "min"),
        last_year=("year", "max"),
    )
    .reset_index()
)


pole_races = df[df["is_pole"]].copy()
pole_stats = (
    pole_races.groupby("circuitId", observed=True)
    .agg(
        pole_races=("raceId", "nunique"),
        pole_wins=("is_win", "sum"),
    )
    .reset_index()
)
pole_stats["pole_to_win_pct"] = (
    pole_stats["pole_wins"] / pole_stats["pole_races"]
) * 100


finishers = df[
    (df["status_category"] == "Finished") & (df["positions_gained"].notna())
].copy()
finishers["abs_pos_change"] = finishers["positions_gained"].abs()

overtake_stats = (
    finishers.groupby("circuitId", observed=True)["abs_pos_change"]
    .mean()
    .reset_index(name="avg_pos_change")
)


circuits_df = (
    circuit_base.merge(pole_stats, on="circuitId", how="left")
    .merge(overtake_stats, on="circuitId", how="left")
    .dropna(subset=["lat", "lng"])
)

scatter_df = circuits_df[circuits_df["races_hosted"] >= min_races].dropna(
    subset=["pole_to_win_pct", "avg_pos_change"]
)


total_circuits = circuits_df["circuitId"].nunique()
total_countries = circuits_df["country"].nunique()

most_hosted = circuits_df.loc[circuits_df["races_hosted"].idxmax()]
if not scatter_df.empty:
    top_pole_circuit = scatter_df.loc[scatter_df["pole_to_win_pct"].idxmax()]
    top_pole_label = f"{top_pole_circuit['pole_to_win_pct']:.1f}%"
    top_pole_name = top_pole_circuit["circuit_name"]
else:
    top_pole_label, top_pole_name = "N/A", "Adjust min. races filter"

k1, k2, k3, k4 = st.columns(4)
k1.metric("Circuits Visited", f"{total_circuits}")
k2.metric("Countries Hosted", f"{total_countries}")
k3.metric(
    "Most Hosted Venue",
    f"{int(most_hosted['races_hosted'])} GPs",
    most_hosted["circuit_name"],
)
k4.metric("Highest Pole-to-Win", top_pole_label, top_pole_name)

st.divider()


st.subheader("Global Circuit Footprint")

fig_map = px.scatter_geo(
    circuits_df,
    lat="lat",
    lon="lng",
    size="races_hosted",
    color="pole_to_win_pct",
    hover_name="circuit_name",
    hover_data={
        "location": True,
        "country": True,
        "races_hosted": True,
        "pole_to_win_pct": ":.1f",
        "first_year": True,
        "last_year": True,
        "lat": False,
        "lng": False,
    },
    color_continuous_scale="RdYlBu_r",
    projection="natural earth",
    size_max=28,
    labels={
        "races_hosted": "Grands Prix Hosted",
        "pole_to_win_pct": "Pole-to-Win (%)",
        "first_year": "First GP",
        "last_year": "Latest GP",
    },
)
fig_map.update_geos(
    showcountries=True,
    countrycolor="rgba(180, 180, 180, 0.4)",
    showland=True,
    landcolor="rgba(240, 242, 246, 0.9)",
    showocean=True,
    oceancolor="rgba(225, 236, 247, 0.5)",
)
fig_map.update_layout(
    margin={"l": 0, "r": 0, "t": 10, "b": 0},
    height=460,
    coloraxis_colorbar={"title": "Pole-to-Win %"},
)
st.plotly_chart(fig_map, width="stretch")

st.divider()


st.subheader(f"Qualifying Dominance vs. Race-Day Position Swaps (Min. {min_races} GPs)")

if scatter_df.empty:
    st.info(
        "No circuits meet the minimum Grands Prix threshold. Lower the slider in the sidebar."
    )
else:
    med_x = scatter_df["avg_pos_change"].median()
    med_y = scatter_df["pole_to_win_pct"].median()

    fig_scatter = px.scatter(
        scatter_df,
        x="avg_pos_change",
        y="pole_to_win_pct",
        size="races_hosted",
        color="country",
        hover_name="circuit_name",
        hover_data={
            "location": True,
            "races_hosted": True,
            "pole_wins": True,
            "pole_to_win_pct": ":.1f",
            "avg_pos_change": ":.2f",
        },
        size_max=30,
        labels={
            "avg_pos_change": "Avg. Positions Changed per Finisher (Grid Volatility)",
            "pole_to_win_pct": "Pole-to-Win Conversion Rate (%)",
            "races_hosted": "Grands Prix Hosted",
            "country": "Country",
        },
    )

    fig_scatter.add_vline(x=med_x, line_dash="dot", line_color="gray", opacity=0.6)
    fig_scatter.add_hline(y=med_y, line_dash="dot", line_color="gray", opacity=0.6)

    fig_scatter.add_annotation(
        x=scatter_df["avg_pos_change"].min(),
        y=scatter_df["pole_to_win_pct"].max(),
        text="Processional (Qualifying is King)",
        showarrow=False,
        xanchor="left",
        yanchor="top",
        font={"size": 11, "color": "gray"},
    )
    fig_scatter.add_annotation(
        x=scatter_df["avg_pos_change"].max(),
        y=scatter_df["pole_to_win_pct"].min(),
        text="Overtaking / Chaotic Circuits",
        showarrow=False,
        xanchor="right",
        yanchor="bottom",
        font={"size": 11, "color": "gray"},
    )

    fig_scatter.update_layout(
        height=500,
        legend={"orientation": "h", "yanchor": "bottom", "y": 1.02, "xanchor": "right", "x": 1},
        margin={"l": 20, "r": 20, "t": 40, "b": 20},
    )
    st.plotly_chart(fig_scatter, width="stretch")
