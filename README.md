# Formula 1 Performance & Reliability Analytics (1950–2026)

![Python](https://img.shields.io/badge/Python-3.11%2B-blue?logo=python&logoColor=white)
![uv](https://img.shields.io/badge/Managed%20by-uv-DE5FE9)
![Streamlit](https://img.shields.io/badge/Streamlit-App-FF4B4B?logo=streamlit&logoColor=white)
![Plotly](https://img.shields.io/badge/Plotly-Interactive-3F4F75?logo=plotly&logoColor=white)
![Parquet](https://img.shields.io/badge/Storage-Apache%20Parquet-50ABF1)

An end-to-end, interactive analytics dashboard examining **77 years of Formula 1 World Championship data (1950–2026)**. Built to quantify how technical regulation resets reshape constructor dynasties, how mechanical reliability evolved across eras, and how pit-wall strategy impacts race outcomes.

> **[Launch Live Interactive Dashboard](https://f1-analytics-1950-2026.streamlit.app)**


---

## Dashboard Architecture (4 Views)

| Page                                   | Core Visualizations                                                                      | Analytical Focus                                                                                                                                         |
| :------------------------------------- | :--------------------------------------------------------------------------------------- | :------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **1. Eras of Dominance**               | Constructor Championship Bump Chart, Era Win-Share Small Multiples, Normalized KPI Cards | Compares dynasties fairly across 8 technical regulation eras (1950 Classic through the 2026 reset) despite changing points systems and calendar lengths. |
| **2. Circuit Explorer**                | Interactive World Map (`scatter_geo`), Pole-to-Win vs. Grid Volatility Quadrant Scatter  | Maps F1's global footprint and separates processional circuits (where qualifying dictates the winner) from overtaking-heavy venues.                      |
| **3. Driver Race Craft & Reliability** | Qualifying vs. Race Finish Dumbbell Chart, 100% Stacked Reliability Area Chart           | Isolates one-lap qualifying specialists from Sunday racers and visualizes the sharp multi-decade collapse in mechanical DNFs.                            |
| **4. Pit Wall & Strategy**             | Constructor Pit-Lane Box Plots, Lap-by-Lap Pace Line Chart with Pit-Stop Overlays        | Evaluates pit-crew execution consistency (2011–2026) and visualizes undercut/overcut strategy windows on individual Grands Prix.                         |

---

## Data Engineering & Performance

Rather than querying 14 raw CSVs on every user interaction, this project uses a decoupled ETL pipeline:

1. **Selective Ingestion:** Filters the Ergast relational schema down to **9 core tables** (`results`, `races`, `drivers`, `constructors`, `circuits`, `status`, `constructor_standings`, `pit_stops`, `lap_times`), dropping redundant tables.
2. **Star-Schema Consolidation:** Pre-joins dimensions and engineers domain features (`era`, `status_category`, `positions_gained`, `is_normal_stop`) into **4 Snappy-compressed `.parquet` files**.
3. **Memory Optimization:** Downcasts `lap_times` (639,000+ rows) to `int32`/`int16`/`float32`, cutting storage footprint by ~80%.
4. **Lazy Caching:** Each Parquet table is loaded independently via `@st.cache_data` so heavy lap-time data is only read into memory when visiting Page 4.

---

## Project Structure

```text
f1_performance_reliability_analytics_1950_2026/
├── app.py                                           # Streamlit entrypoint & navigation router
├── app_pages/
│   ├── 1_eras_of_dominance.py                       # Regulation eras & constructor bump chart
│   ├── 2_circuits_map.py                            # Global circuit map & pole-to-win scatter
│   ├── 3_driver_race_craft.py                       # Quali-vs-finish dumbbell & DNF area chart
│   └── 4_pit_wall_strategy.py                       # Pit-lane box plots & lap pace explorer
├── data/
│   └── processed/                                   # 4 optimized .parquet files
├── src/
│   └── f1_performance_reliability_analytics_1950_2026/
│       ├── __init__.py
│       ├── process_f1.py                            # KaggleHub ETL & feature engineering
│       └── data_loader.py                           # Path-safe @st.cache_data Parquet loaders
├── pyproject.toml                                   # Project metadata & dependencies (uv)
├── uv.lock                                          # Reproducible lockfile
└── README.md
```

---

## Quickstart

This repository uses `uv` for fast, reproducible dependency management.

```bash
# 1. Clone the repository
git clone [https://github.com/Aradhyagodambe/f1_performance_reliability_analytics_1950_2026.git](https://github.com/Aradhyagodambe/f1_performance_reliability_analytics_1950_2026.git)
cd f1_performance_reliability_analytics_1950_2026

# 2. Install dependencies from uv.lock
uv sync

# 3. (Optional) Re-run the ETL pipeline to regenerate Parquet files
uv run python -m f1_performance_reliability_analytics_1950_2026.process_f1

# 4. Launch the Streamlit dashboard
uv run streamlit run app.py
```

---

## Data Caveats & Methodology

- **Cross-Era Normalization:** Because Formula 1 awarded 8 points for a win in 1950 and 25 points in the modern era, cross-era comparisons rely on **Win Rate (%)** and **Era Win Share (%)** rather than raw career points.
- **Temporal Boundaries:** Historical metrics are explicitly scoped to match source data availability—race results & reliability span **1950–2026**, lap times span **1996–2026**, and pit stops span **2011–2026**.
- **Pit-Lane vs. Stationary Time:** The Ergast `pit_stops` table measures total pit-lane transit time (entry to exit, ~20–25s), not stationary tire-change time (~2.5s). Stops outside 10–60 seconds (e.g., red flags or garage repairs) are flagged and filterable.
- **Pit-Lane Starts (`grid = 0`):** Drivers starting from the pit lane are excluded from `positions_gained` calculations to avoid inflating average grid-to-flag gains.

---

## Data Source & License

- **Dataset:** Formula 1 World Championship (1950–2026) on Kaggle (Ergast schema).
- **License:** MIT License.
