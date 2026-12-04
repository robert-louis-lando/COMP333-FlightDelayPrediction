"""Freeze 10,000 rows from the existing feature-selected notebook's exact test split."""

import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data/staging/08_integrated/flights_airports_weather_2024.parquet"
OUTPUT = ROOT / "data/staging/10_feature_selected_comparison"
PRIVATE = ROOT / "data/blind_test_private"
TARGET = "DepDel15"
NUMERIC = (
    "DepTime", "temperature", "wind_speed", "visibility", "dew_point_temperature",
    "station_level_pressure", "precipitation", "relative_humidity",
)
AIRPORTS = ("OriginAirportSeqID", "DestAirportSeqID")
CALENDAR = ("FlightDate_month", "FlightDate_day", "FlightDate_day_of_week")
FEATURES = (*NUMERIC, *AIRPORTS, *CALENDAR)
SPLIT_SEED = 42  # same as thirdtimesthecharm.ipynb
SAMPLE_SEED = 333


def feature_frame(path):
    # These are exactly the columns left by the feature-selected notebook's drops.
    frame = pd.read_parquet(path, columns=[*NUMERIC, *AIRPORTS, "FlightDate", TARGET]).dropna().copy()
    numeric = [*NUMERIC, TARGET]
    frame[numeric] = frame[numeric].apply(pd.to_numeric, errors="coerce")
    frame = frame.dropna().copy()
    date = pd.to_datetime(frame.pop("FlightDate"), errors="coerce")
    frame[CALENDAR[0]], frame[CALENDAR[1]], frame[CALENDAR[2]] = date.dt.month, date.dt.day, date.dt.day_of_week
    if not frame[TARGET].isin([0, 1]).all():
        raise ValueError("Expected binary DepDel15 labels")
    return frame[[*FEATURES, TARGET]]


def checksum(path):
    return sha256(path.read_bytes()).hexdigest()


def prepare(force=False):
    files = (
        OUTPUT / "features.csv", OUTPUT / "labeled_examples.csv", OUTPUT / "protocol.json",
        PRIVATE / "feature_selected_test_map.csv", PRIVATE / "feature_selected_answer_key.csv",
    )
    if not force and any(path.exists() for path in files):
        raise FileExistsError("Feature-selected holdout files already exist; use --force to rebuild.")
    frame = feature_frame(SOURCE)
    y = frame[TARGET]
    train_rows, test_rows = train_test_split(frame.index.to_numpy(), test_size=0.2,
                                            random_state=SPLIT_SEED, stratify=y)
    fit_rows, _ = train_test_split(train_rows, test_size=0.1, random_state=SPLIT_SEED,
                                  stratify=y.loc[train_rows])
    if len(test_rows) < 10_000:
        raise ValueError("Not enough test flights for the frozen subset")
    rng = np.random.default_rng(SAMPLE_SEED)
    sample = rng.choice(test_rows, 10_000, replace=False)
    selected = frame.loc[sample, list(FEATURES)].reset_index(drop=True)
    selected.insert(0, "flight_id", [f"FSL{i:05d}" for i in range(1, len(sample) + 1)])
    test_map = pd.DataFrame({"flight_id": selected.flight_id, "source_row": sample})
    key = pd.DataFrame({"flight_id": selected.flight_id, "dep_delay_ge_15": y.loc[sample].to_numpy(dtype=int)})

    fit_labels = y.loc[fit_rows].to_numpy()
    example_rows = np.concatenate([rng.choice(fit_rows[fit_labels == label], size, replace=False)
                                   for label, size in ((0, 8), (1, 4))])
    rng.shuffle(example_rows)
    examples = frame.loc[example_rows, [*FEATURES, TARGET]].reset_index(drop=True)
    examples.insert(0, "flight_id", [f"EX{i:03d}" for i in range(1, len(examples) + 1)])
    examples[TARGET] = examples[TARGET].astype(int)
    assert not set(example_rows).intersection(sample)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    PRIVATE.mkdir(parents=True, exist_ok=True)
    features_path, examples_path, protocol_path, map_path, key_path = files
    for path, data in ((features_path, selected), (examples_path, examples), (map_path, test_map), (key_path, key)):
        data.to_csv(path, index=False, lineterminator="\n")
    protocol = {
        "variant": "Feature-selected / retrospective", "target": TARGET,
        "split_seed": SPLIT_SEED, "sample_seed": SAMPLE_SEED, "test_fraction": 0.2,
        "eligible_rows": len(frame), "outer_train_rows": len(train_rows), "outer_test_rows": len(test_rows),
        "test_sample_rows": len(sample), "predictors": list(FEATURES),
        "features_sha256": checksum(features_path), "examples_sha256": checksum(examples_path),
    }
    protocol_path.write_text(json.dumps(protocol, indent=2) + "\n", encoding="utf-8")
    print(f"Exported {len(sample):,} of {len(test_rows):,} feature-selected test flights to {OUTPUT.relative_to(ROOT)}")
    print(f"Existing stratified split: {len(train_rows):,} train, {len(test_rows):,} test; 12 examples from the ML fit fold only.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--force", action="store_true")
    prepare(parser.parse_args().force)
