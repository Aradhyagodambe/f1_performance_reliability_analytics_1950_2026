from pathlib import Path

import pandas as pd
import streamlit as st

DATA_DIR = Path(__file__).resolve().parents[2] / "data" / "processed"


@st.cache_data(show_spinner="Loading race results...")
def load_results() -> pd.DataFrame:
    return pd.read_parquet(DATA_DIR / "results_master.parquet")


@st.cache_data(show_spinner="Loading constructor standings...")
def load_constructor_standings() -> pd.DataFrame:
    return pd.read_parquet(DATA_DIR / "constructor_standings.parquet")


@st.cache_data(show_spinner="Loading pit stop data...")
def load_pit_stops() -> pd.DataFrame:
    return pd.read_parquet(DATA_DIR / "pit_stops.parquet")


@st.cache_data(show_spinner="Loading lap times...")
def load_lap_times() -> pd.DataFrame:
    return pd.read_parquet(DATA_DIR / "lap_times.parquet")
