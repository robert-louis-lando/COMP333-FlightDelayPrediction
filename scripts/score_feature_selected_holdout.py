"""Score frozen feature-selected ML, Luna, and Sol predictions on the same 10,000 flights."""

import argparse
import csv
from decimal import Decimal
from pathlib import Path

from sklearn.metrics import average_precision_score, f1_score, precision_score, recall_score


ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT.parent / "blindTest/feature-selected"
OUTPUT = ROOT / "data/staging/10_feature_selected_comparison"
IDS = [f"FSL{i:05d}" for i in range(1, 10_001)]
FIELDS = ["flight_id", "prob_dep_delay_ge_15", "predicted_dep_delay_ge_15"]
CUTOFF = Decimal("0.50")


def read_predictions(path):
    with path.open(newline="", encoding="utf-8") as source:
        reader = csv.reader(source, strict=True)
        if next(reader, None) != FIELDS:
            raise ValueError(f"{path}: unexpected prediction header")
        rows = list(reader)
    if len(rows) != len(IDS):
        raise ValueError(f"{path}: expected {len(IDS):,} predictions, got {len(rows):,}")
    probabilities, classes = [], []
    for expected, row in zip(IDS, rows, strict=True):
        if len(row) != 3 or row[0] != expected:
            raise ValueError(f"{path}: expected prediction for {expected}")
        prob = Decimal(row[1])
        if not prob.is_finite() or not 0 <= prob <= 1 or row[2] != str(int(prob >= CUTOFF)):
            raise ValueError(f"{path}: invalid probability or class for {expected}")
        probabilities.append(float(prob))
        classes.append(int(row[2]))
    return probabilities, classes


def read_key(path):
    with path.open(newline="", encoding="utf-8") as source:
        reader = csv.reader(source, strict=True)
        if next(reader, None) != ["flight_id", "dep_delay_ge_15"]:
            raise ValueError("Unexpected answer key header")
        rows = list(reader)
    if any(len(row) != 2 or row[1] not in {"0", "1"} for row in rows):
        raise ValueError("Invalid class in the answer key")
    labels = {flight_id: int(label) for flight_id, label in rows}
    if len(rows) != len(IDS) or set(labels) != set(IDS):
        raise ValueError("The answer key does not match the fixed holdout IDs")
    return [labels[flight_id] for flight_id in IDS]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ml", type=Path, default=OUTPUT / "ml_predictions.csv")
    parser.add_argument("--sol", type=Path, default=RUNS / "sol/predictions.csv")
    parser.add_argument("--luna", type=Path, default=RUNS / "luna/predictions.csv")
    parser.add_argument("--key", type=Path, default=ROOT / "data/blind_test_private/feature_selected_answer_key.csv")
    args = parser.parse_args()
    predictions = {name: read_predictions(path) for name, path in (("ML", args.ml), ("Sol", args.sol), ("Luna", args.luna))}
    labels = read_key(args.key)  # not read until every frozen prediction file is complete
    print(f"{'Model':<8} {'Avg precision':>14} {'Binary F1 @ 0.50':>16} {'Macro F1 @ 0.50':>15} "
          f"{'Precision @ 0.50':>16} {'Recall @ 0.50':>13}")
    for name, (probabilities, classes) in predictions.items():
        print(f"{name:<8} {average_precision_score(labels, probabilities):14.4f} "
              f"{f1_score(labels, classes, average='binary', zero_division=0):16.4f} "
              f"{f1_score(labels, classes, average='macro', zero_division=0):15.4f} "
              f"{precision_score(labels, classes, zero_division=0):16.4f} "
              f"{recall_score(labels, classes, zero_division=0):13.4f}")


if __name__ == "__main__":
    main()
