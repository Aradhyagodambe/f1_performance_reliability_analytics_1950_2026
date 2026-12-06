import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from f1_performance_reliability_analytics_1950_2026.data_loader import load_results

st.title(" Driver Race Craft & Reliability")
st.caption(
    "Separating one-lap qualifying pace from Sunday execution, and tracking the collapse of mechanical DNFs."
)

results = load_results()


min_year, max_year = int(results["year"].min()), int(results["year"].max())

with st.sidebar:
    st.header("Filters")
    year_range = st.slider(
        "Season Range",
        min_value=min_year,
        max_value=max_year,
        value=(1990, max_year),
    )
    min_starts = st.slider(
        "Min. Race Starts (Driver Dumbbell)",
        min_value=10,
        max_value=150,
        value=50,
        step=5,
    )
    top_n_drivers = st.slider(
        "Drivers Shown in Dumbbell Chart",
        min_value=10,
        max_value=30,
        value=18,
    )
    finishers_only = st.toggle(
        "Classified Finishers Only (Dumbbell)",
        value=True,
        help="Excludes DNFs so mechanical failures don't distort a driver's average Sunday finishing position.",
    )

df = results[results["year"].between(year_range[0], year_range[1])].copy()

if df.empty:
    st.warning("No race data available for the selected year range.")
    st.stop()


craft_base = df[df["grid"] > 0].copy()
if finishers_only:
    craft_base = craft_base[craft_base["status_category"] == "Finished"]

driver_craft = (
    craft_base.groupby("driver_name", observed=True)
    .agg(
        starts=("raceId", "nunique"),
        avg_grid=("grid", "mean"),
        avg_finish=("positionOrder", "mean"),
        avg_gained=("positions_gained", "mean"),
    )
    .query("starts >= @min_starts")
    .reset_index()
)


rel_counts = (
    df.groupby(["year", "status_category"], observed=True)["resultId"]
    .count()
    .reset_index(name="count")
)
rel_counts["year_total"] = rel_counts.groupby("year")["count"].transform("sum")
rel_counts["pct"] = (rel_counts["count"] / rel_counts["year_total"]) * 100


total_entries = len(df)
finish_rate = (df["status_category"] == "Finished").mean() * 100
mech_dnf_rate = (df["status_category"] == "Mechanical DNF").mean() * 100

if not driver_craft.empty:
    best_gainer = driver_craft.loc[driver_craft["avg_gained"].idxmax()]
    gainer_val = f"+{best_gainer['avg_gained']:.2f} pos"
    gainer_name = best_gainer["driver_name"]
    best_qual = driver_craft.loc[driver_craft["avg_grid"].idxmin()]
    qual_val = f"P{best_qual['avg_grid']:.2f}"
    qual_name = best_qual["driver_name"]
else:
    gainer_val, gainer_name = "N/A", "Lower min. starts"
    qual_val, qual_name = "N/A", "Lower min. starts"

k1, k2, k3, k4 = st.columns(4)
k1.metric("Overall Finish Rate", f"{finish_rate:.1f}%", f"{total_entries:,} entries")
k2.metric("Mechanical DNF Rate", f"{mech_dnf_rate:.1f}%")
k3.metric("Top Sunday Gainer", gainer_val, gainer_name)
k4.metric("Best Avg. Qualifier", qual_val, qual_name)

st.divider()


st.subheader(
    f"Qualifying Grid vs. Race Finish — Top {top_n_drivers} Drivers by Avg. Finish"
)
st.caption(
    "Green lines indicate drivers who finish ahead of their starting grid on average; red lines indicate a net drop. Further right = closer to P1."
)

if driver_craft.empty:
    st.info(
        "No drivers meet the minimum starts threshold. Lower the slider in the sidebar."
    )
else:
    plot_df = (
        driver_craft.sort_values("avg_finish", ascending=True)
        .head(top_n_drivers)
        .sort_values("avg_finish", ascending=False)
    )

    fig_dumbbell = go.Figure()

    for _, row in plot_df.iterrows():
        gained = row["avg_finish"] <= row["avg_grid"]
        line_color = "#2ca02c" if gained else "#d62728"
        fig_dumbbell.add_trace(
            go.Scatter(
                x=[row["avg_grid"], row["avg_finish"]],
                y=[row["driver_name"], row["driver_name"]],
                mode="lines",
                line={"color": line_color, "width": 3},
                showlegend=False,
                hoverinfo="skip",
            )
        )

    fig_dumbbell.add_trace(
        go.Scatter(
            x=plot_df["avg_grid"],
            y=plot_df["driver_name"],
            mode="markers",
            name="Avg. Qualifying Grid",
            marker={
                "color": "#636efa", "size": 10, "symbol": "circle-open", "line": {"width": 2.5}
            },
            customdata=plot_df[["starts", "avg_gained"]],
            hovertemplate=(
                "<b>%{y}</b><br>"
                "Avg. Grid: P%{x:.2f}<br>"
                "Starts: %{customdata[0]}<br>"
                "Avg. Net Change: %{customdata[1]:+.2f}<extra></extra>"
            ),
        )
    )

    fig_dumbbell.add_trace(
        go.Scatter(
            x=plot_df["avg_finish"],
            y=plot_df["driver_name"],
            mode="markers",
            name="Avg. Finish Position",
            marker={"color": "#ef553b", "size": 10, "symbol": "circle"},
            customdata=plot_df[["starts", "avg_gained"]],
            hovertemplate=(
                "<b>%{y}</b><br>"
                "Avg. Finish: P%{x:.2f}<br>"
                "Starts: %{customdata[0]}<br>"
                "Avg. Net Change: %{customdata[1]:+.2f}<extra></extra>"
            ),
        )
    )

    fig_dumbbell.update_xaxes(
        autorange="reversed",
        title="Position (P1 on Right)",
        dtick=1,
    )
    fig_dumbbell.update_layout(
        height=max(420, len(plot_df) * 28),
        legend={"orientation": "h", "yanchor": "bottom", "y": 1.02, "xanchor": "right", "x": 1},
        margin={"l": 20, "r": 20, "t": 40, "b": 20},
    )
    st.plotly_chart(fig_dumbbell, width="stretch")

st.divider()


st.subheader("The Reliability Revolution: Race Outcomes Over Time (%)")

status_order = ["Finished", "Mechanical DNF", "Collision / Incident", "Other / DSQ"]
color_map = {
    "Finished": "#2ca02c",
    "Mechanical DNF": "#d62728",
    "Collision / Incident": "#ff7f0e",
    "Other / DSQ": "#7f7f7f",
}

fig_rel = px.area(
    rel_counts,
    x="year",
    y="pct",
    color="status_category",
    category_orders={"status_category": status_order},
    color_discrete_map=color_map,
    hover_data={"count": True, "pct": ":.1f"},
    labels={
        "year": "Season",
        "pct": "Share of Race Entries (%)",
        "status_category": "Outcome",
        "count": "Entries",
    },
)
fig_rel.update_yaxes(range=[0, 100], ticksuffix="%")
fig_rel.update_layout(
    hovermode="x unified",
    height=440,
    legend={"orientation": "h", "yanchor": "bottom", "y": 1.02, "xanchor": "right", "x": 1},
    margin={"l": 20, "r": 20, "t": 40, "b": 20},
)
st.plotly_chart(fig_rel, width="stretch")
