from pathlib import Path

import kagglehub
import numpy as np
import pandas as pd

path = kagglehub.dataset_download(
    "samuelpombourcq/formula-1-world-championship-1950-2026"
)
print("Path to dataset files:", path)


RAW_DIR = Path(path)
OUT_DIR = Path("data/processed")
OUT_DIR.mkdir(parents=True, exist_ok=True)


def load_csv(filename: str) -> pd.DataFrame:
    """Load an Ergast-format CSV, converting '\\N' placeholders to NaN."""
    return pd.read_csv(RAW_DIR / filename, na_values=["\\N", ""], low_memory=False)


def assign_era(year: int) -> str:
    """Map season year to F1 technical regulation eras."""
    if year <= 1965:
        return "1950–1965: Classic Era"
    elif year <= 1982:
        return "1966–1982: Cosworth & Early Aero"
    elif year <= 1994:
        return "1983–1994: Turbo & Electronics"
    elif year <= 2005:
        return "1995–2005: V10 Era"
    elif year <= 2013:
        return "2006–2013: V8 Era"
    elif year <= 2021:
        return "2014–2021: Turbo-Hybrid Era"
    elif year <= 2025:
        return "2022–2025: Ground Effect"
    return "2026+: New Regs Era"


def categorize_status(status: str) -> str:
    """Group 130+ granular FIA status codes into 4 reliability buckets."""
    s = str(status).lower()
    if s == "finished" or s.startswith("+"):
        return "Finished"
    if any(
        k in s
        for k in [
            "collision",
            "accident",
            "spun off",
            "crash",
            "damage",
            "puncture",
            "debris",
        ]
    ):
        return "Collision / Incident"
    if any(
        k in s
        for k in [
            "disqualified",
            "excluded",
            "withdrew",
            "did not",
            "illness",
            "injured",
            "retired",
        ]
    ):
        return "Other / DSQ"
    return "Mechanical DNF"


def main():
    print("Loading 9 raw CSV files...")
    results = load_csv("results.csv")
    races = load_csv("races.csv")
    drivers = load_csv("drivers.csv")
    constructors = load_csv("constructors.csv")
    circuits = load_csv("circuits.csv")
    status = load_csv("status.csv")
    constructor_standings = load_csv("constructor_standings.csv")
    pit_stops = load_csv("pit_stops.csv")
    lap_times = load_csv("lap_times.csv")

    races["date"] = pd.to_datetime(races["date"], errors="coerce")
    races["era"] = races["year"].apply(assign_era)
    races_clean = races[
        ["raceId", "year", "round", "circuitId", "name", "date", "era"]
    ].rename(columns={"name": "race_name"})

    drivers["driver_name"] = drivers["forename"] + " " + drivers["surname"]
    drivers_clean = drivers[
        ["driverId", "driverRef", "code", "driver_name", "nationality"]
    ].rename(columns={"nationality": "driver_nationality"})

    constructors_clean = constructors[
        ["constructorId", "constructorRef", "name", "nationality"]
    ].rename(
        columns={"name": "constructor_name", "nationality": "constructor_nationality"}
    )

    circuits_clean = circuits[
        ["circuitId", "name", "location", "country", "lat", "lng"]
    ].rename(columns={"name": "circuit_name"})

    status["status_category"] = status["status"].apply(categorize_status)

    results_master = (
        results[
            [
                "resultId",
                "raceId",
                "driverId",
                "constructorId",
                "grid",
                "positionOrder",
                "points",
                "laps",
                "statusId",
            ]
        ]
        .merge(races_clean, on="raceId", how="left")
        .merge(drivers_clean, on="driverId", how="left")
        .merge(constructors_clean, on="constructorId", how="left")
        .merge(circuits_clean, on="circuitId", how="left")
        .merge(status, on="statusId", how="left")
    )

    results_master["is_win"] = results_master["positionOrder"] == 1
    results_master["is_podium"] = results_master["positionOrder"] <= 3
    results_master["is_pole"] = results_master["grid"] == 1
    results_master["pit_lane_start"] = results_master["grid"] == 0
    results_master["positions_gained"] = np.where(
        results_master["grid"] > 0,
        results_master["grid"] - results_master["positionOrder"],
        np.nan,
    )

    for col in ["era", "status_category", "constructor_name", "country"]:
        results_master[col] = results_master[col].astype("category")

    results_master.to_parquet(
        OUT_DIR / "results_master.parquet", index=False, compression="snappy"
    )

    final_rounds = races_clean.groupby("year")["round"].transform("max")
    final_race_ids = races_clean.loc[
        races_clean["round"] == final_rounds, ["raceId", "year", "era"]
    ]

    standings_clean = (
        constructor_standings[["raceId", "constructorId", "points", "position", "wins"]]
        .merge(final_race_ids, on="raceId", how="inner")
        .merge(constructors_clean, on="constructorId", how="left")
        .sort_values(["year", "position"])
    )
    standings_clean.to_parquet(
        OUT_DIR / "constructor_standings.parquet", index=False, compression="snappy"
    )

    driver_team_map = results[["raceId", "driverId", "constructorId"]].drop_duplicates()
    pit_stops_clean = (
        pit_stops[["raceId", "driverId", "stop", "lap", "milliseconds"]]
        .merge(
            races_clean[["raceId", "year", "race_name", "era"]], on="raceId", how="left"
        )
        .merge(
            drivers_clean[["driverId", "driver_name", "code"]],
            on="driverId",
            how="left",
        )
        .merge(driver_team_map, on=["raceId", "driverId"], how="left")
        .merge(
            constructors_clean[["constructorId", "constructor_name"]],
            on="constructorId",
            how="left",
        )
    )
    pit_stops_clean["duration_sec"] = (pit_stops_clean["milliseconds"] / 1000.0).astype(
        "float32"
    )
    pit_stops_clean["is_normal_stop"] = pit_stops_clean["duration_sec"].between(
        10.0, 60.0
    )
    pit_stops_clean.to_parquet(
        OUT_DIR / "pit_stops.parquet", index=False, compression="snappy"
    )

    lap_times_clean = lap_times[
        ["raceId", "driverId", "lap", "position", "milliseconds"]
    ].copy()
    lap_times_clean["lap_time_sec"] = (lap_times_clean["milliseconds"] / 1000.0).astype(
        "float32"
    )
    lap_times_clean["raceId"] = lap_times_clean["raceId"].astype("Int32")
    lap_times_clean["driverId"] = lap_times_clean["driverId"].astype("Int32")
    lap_times_clean["lap"] = lap_times_clean["lap"].astype("Int16")
    lap_times_clean["position"] = lap_times_clean["position"].astype("Int8")
    lap_times_clean = lap_times_clean.drop(columns=["milliseconds"])

    lap_times_clean.to_parquet(
        OUT_DIR / "lap_times.parquet", index=False, compression="snappy"
    )

    print(f"Done! Optimized Parquet files saved to {OUT_DIR.resolve()}")


if __name__ == "__main__":
    main()
