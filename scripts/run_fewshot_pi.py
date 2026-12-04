#!/usr/bin/env python3
"""Run the same 12 labeled examples plus an unlabeled test batch through Codex Pi."""

import argparse
import csv
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
import fcntl
from hashlib import file_digest, sha256
from io import StringIO
from itertools import islice
import json
from pathlib import Path
import subprocess
import sys
from time import monotonic, sleep


HERE = Path(__file__).resolve().parent
PROVIDER = "openai-codex"
MODELS = {"luna": f"{PROVIDER}/gpt-6-luna", "sol": f"{PROVIDER}/gpt-6.2-sol"}
FEATURE_FIELDS = (
    "flight_id", "origin", "destination", "marketing_carrier", "scheduled_departure_local",
    "scheduled_duration_minutes", "distance_miles", "cutoff_utc",
    *(f"{side}_{field}" for side in ("origin", "destination") for field in (
        "report_utc", "temperature_c", "wind_speed_mps", "wind_gust_mps", "visibility_km",
        "ceiling_m", "present_weather",
    )),
)
FEATURE_SELECTED_FIELDS = (
    "flight_id", "DepTime", "temperature", "wind_speed", "visibility", "dew_point_temperature",
    "station_level_pressure", "precipitation", "relative_humidity", "OriginAirportSeqID",
    "DestAirportSeqID", "FlightDate_month", "FlightDate_day", "FlightDate_day_of_week",
)
MODEL_FIELDS = ("flight_id", "prob_dep_delay_ge_15")
OUTPUT_FIELDS = (*MODEL_FIELDS, "predicted_dep_delay_ge_15")
CUTOFF = Decimal("0.50")


class InvalidBatch(ValueError):
    """The model response did not contain all predictions in the requested format."""


def fields_for(protocol):
    return FEATURE_SELECTED_FIELDS if protocol == "feature-selected" else FEATURE_FIELDS


def feature_rows(handle, protocol):
    fields = fields_for(protocol)
    prefix = "FSL" if protocol == "feature-selected" else "FNL"
    reader = csv.reader(handle, strict=True)
    if next(reader, None) != list(fields):
        raise ValueError("Expected the feature-only columns for this comparison protocol")
    for number, row in enumerate(reader, 1):
        if (len(row) != len(fields) or row[0] != f"{prefix}{number:05d}"
                or (protocol == "december" and not row[4].startswith("2024-12-"))):
            raise ValueError(f"Invalid or out-of-order {protocol} flight at row {number}")
        yield row


def read_examples(path, protocol):
    fields = fields_for(protocol)
    with path.open(newline="", encoding="utf-8") as source:
        reader = csv.reader(source, strict=True)
        if next(reader, None) != [*fields, "DepDel15"]:
            raise ValueError("Labeled example CSV must match the input schema plus DepDel15")
        rows = list(reader)

    def valid_example(index, row):
        if len(row) != len(fields) + 1 or row[-1] not in {"0", "1"}:
            return False
        if protocol == "feature-selected":
            return row[0] == f"EX{index:03d}"
        return row[0].startswith("TRN") and "2024-01-01" <= row[4] < "2024-11-01"

    if (len(rows) != 12 or not all(valid_example(i, row) for i, row in enumerate(rows, 1))
            or len({row[0] for row in rows}) != 12 or sum(row[-1] == "1" for row in rows) != 4):
        raise ValueError("Expected 12 unique training examples: 4 positive and 8 negative")
    text = StringIO()
    writer = csv.writer(text, lineterminator="\n")
    writer.writerow([*fields, "DepDel15"])
    writer.writerows(rows)
    return text.getvalue()


def probability_class(text):
    try:
        probability = Decimal(text)
    except InvalidOperation as exc:
        raise InvalidBatch("Probability was not numeric") from exc
    if not probability.is_finite() or not 0 <= probability <= 1:
        raise InvalidBatch("Probability was outside [0, 1]")
    return str(int(probability >= CUTOFF))


def parse_predictions(text, batch):
    try:
        reader = csv.reader(StringIO(text.strip()), strict=True)
        if next(reader, None) != list(MODEL_FIELDS):
            raise InvalidBatch("Response did not start with the expected CSV header")
        received = list(reader)
    except csv.Error as exc:
        raise InvalidBatch("Invalid CSV from Pi") from exc
    if len(received) != len(batch):
        raise InvalidBatch(f"Expected {len(batch)} rows, got {len(received)}")
    predictions = []
    for expected, row in zip(batch, received, strict=True):
        if len(row) != 2 or row[0] != expected[0]:
            raise InvalidBatch(f"Expected a prediction for {expected[0]}")
        text_probability = row[1].strip()
        predictions.append((row[0], text_probability, probability_class(text_probability)))
    return predictions


def verify_codex_login(model):
    result = subprocess.run(
        ["pi", "auth", "check", "--provider", PROVIDER, "--model", model, "--json"],
        capture_output=True, text=True, cwd=HERE, timeout=60,
    )
    try:
        auth = json.loads(result.stdout)
    except json.JSONDecodeError:
        auth = {}
    if (result.returncode or auth.get("status") != "ready" or auth.get("provider") != PROVIDER
            or auth.get("authType") != "oauth"):
        raise RuntimeError("Codex OAuth is not ready. Run `pi auth login openai-codex` and try again. No API-key fallback is allowed.")


def ask_pi(args, batch, examples):
    payload = StringIO()
    payload.write("=== LABELED TRAINING EXAMPLES (do not predict these) ===\n")
    payload.write(examples)
    test_name = "FEATURE-SELECTED" if args.protocol == "feature-selected" else "DECEMBER"
    payload.write(f"\n=== UNLABELED {test_name} TEST FLIGHTS (predict these only) ===\n")
    writer = csv.writer(payload, lineterminator="\n")
    writer.writerow(fields_for(args.protocol))
    writer.writerows(batch)
    command = [
        "pi", "--print", "--provider", PROVIDER, "--model", args.model, "--thinking", args.thinking,
        "--no-session", "--no-tools", "--no-extensions", "--no-mcp", "--no-context-files",
        "--no-skills", "--no-prompt-templates", "--no-approve", "--system-prompt", str(args.prompt.resolve()),
        "Use the labeled examples, then predict each unlabeled row. Return only the requested CSV.",
    ]
    for attempt in range(3):
        try:
            result = subprocess.run(command, input=payload.getvalue(), text=True,
                                    capture_output=True, timeout=args.timeout, cwd=HERE)
        except subprocess.TimeoutExpired:
            if attempt == 2:
                raise RuntimeError(f"Pi timed out at {batch[0][0]}; rerun to resume") from None
        else:
            if result.returncode == 0:
                return parse_predictions(result.stdout, batch)
            error = result.stderr.strip()
            if result.stdout and "output token limit" in error.lower():
                raise InvalidBatch("Response hit Pi's output token limit")
            if attempt == 2 or any(x in error.lower() for x in ("not logged in", "unauthorized", "no api key", "quota")):
                raise RuntimeError(f"Pi failed at {batch[0][0]}: {error[-1200:] or f'exit {result.returncode}'}")
        sleep(2 ** attempt)
    raise AssertionError("unreachable")


def classify(args, batch, examples):
    try:
        predictions = ask_pi(args, batch, examples)
    except InvalidBatch as exc:
        if len(batch) == 1:
            try:
                predictions = ask_pi(args, batch, examples)
            except InvalidBatch as invalid:
                raise RuntimeError(f"Cannot validate prediction for {batch[0][0]}: {invalid}") from invalid
        else:
            print(f"{batch[0][0]}–{batch[-1][0]}: {exc}; retrying in smaller batches", flush=True)
            midpoint = len(batch) // 2
            yield from classify(args, batch[:midpoint], examples)
            yield from classify(args, batch[midpoint:], examples)
            return
    yield predictions


def checkpoint(handle, rows, manifest, config):
    exists = handle.seek(0, 2) > 0
    if manifest.exists():
        stored = json.loads(manifest.read_text(encoding="utf-8"))
        stored.pop("started_utc", None)
        if stored != config:
            raise ValueError("Input, examples, prompt, or model settings changed; use another --output or restore the original settings")
    elif exists:
        raise ValueError("Existing output has no metadata; use another --output")
    else:
        with manifest.open("x", encoding="utf-8") as target:
            json.dump({**config, "started_utc": datetime.now(timezone.utc).isoformat()}, target, indent=2)
            target.write("\n")
    count = 0
    if exists:
        handle.seek(0)
        reader = csv.reader(handle, strict=True)
        if next(reader, None) != list(OUTPUT_FIELDS):
            raise ValueError("Existing output has the wrong CSV header")
        for entry in reader:
            expected = next(rows, None)
            if (len(entry) != 3 or expected is None or entry[0] != expected[0]
                    or entry[2] != probability_class(entry[1])):
                raise ValueError(f"Existing output is not a valid input prefix at row {count + 1}")
            count += 1
    handle.seek(0, 2)
    writer = csv.writer(handle, lineterminator="\n")
    if not exists:
        writer.writerow(OUTPUT_FIELDS)
        handle.flush()
    return count, writer


def run(args):
    manifest = args.output.with_suffix(".metadata.json")
    if len({p.resolve() for p in (args.input, args.examples, args.prompt, args.output, manifest)}) != 5:
        raise ValueError("Input, examples, prompt, output, and metadata must be different files")
    examples = read_examples(args.examples, args.protocol)
    verify_codex_login(args.model)
    print(f"Codex OAuth ready. Validating {args.input.name} ...", flush=True)
    with args.input.open("rb") as data:
        config = {
            "input_sha256": file_digest(data, "sha256").hexdigest(),
            "examples_sha256": sha256(examples.encode()).hexdigest(),
            "prompt_sha256": sha256(args.prompt.read_bytes()).hexdigest(),
            "model": args.model, "thinking": args.thinking, "batch_size": args.batch_size,
            "classification_cutoff": str(CUTOFF), "output_columns": list(OUTPUT_FIELDS),
        }
    with args.input.open(newline="", encoding="utf-8") as source:
        total = sum(1 for _ in feature_rows(source, args.protocol))
        if total != 10_000:
            raise ValueError(f"Expected the frozen 10,000-flight {args.protocol} test set, got {total:,} rows")
        source.seek(0)
        rows = feature_rows(source, args.protocol)
        with args.output.open("a+", newline="", encoding="utf-8") as output:
            try:
                fcntl.flock(output, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as exc:
                raise ValueError("Another process is writing this output") from exc
            if output.seek(0, 2):
                with args.output.open("rb") as previous:
                    previous.seek(-1, 2)
                    if previous.read(1) != b"\n":
                        raise ValueError("Output ends in a partial line; recover it before resuming")
            saved, writer = checkpoint(output, rows, manifest, config)
            print(f"Starting at {saved:,}/{total:,} saved using {args.model}", flush=True)
            started = monotonic()
            initial = saved
            remaining = total - saved if args.limit is None else min(args.limit, total - saved)
            while remaining:
                batch = list(islice(rows, min(remaining, args.batch_size)))
                if not batch:
                    raise RuntimeError("Input ended before the validated row count")
                print(f"Sending {batch[0][0]}–{batch[-1][0]} to Pi ...", flush=True)
                for predictions in classify(args, batch, examples):
                    writer.writerows(predictions)
                    output.flush()
                    saved += len(predictions)
                    remaining -= len(predictions)
                    rate = (saved - initial) / max(monotonic() - started, 0.001)
                    print(f"Saved {saved:,}/{total:,} ({saved / total:.2%}); {rate:.2f} flights/s", flush=True)
            print(f"{'Complete' if saved == total else 'Stopped at --limit'}: {args.output}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=HERE / "features.csv")
    parser.add_argument("--examples", type=Path, default=HERE / "labeled_examples.csv")
    parser.add_argument("--prompt", type=Path, default=HERE / "prompt.txt")
    parser.add_argument("--output", type=Path, default=HERE / "predictions.csv")
    parser.add_argument("--protocol", choices=("december", "feature-selected"),
                        default="feature-selected" if HERE.parent.name == "feature-selected" else "december")
    model = MODELS.get(HERE.name.lower())
    parser.add_argument("--model", default=model, required=model is None,
                        choices=tuple(MODELS.values()), help="Codex model ID (OAuth only)")
    parser.add_argument("--thinking", default="low", choices=("off", "minimal", "low", "medium", "high", "xhigh", "max"))
    parser.add_argument("--batch-size", type=int, default=200)
    parser.add_argument("--limit", type=int, help="maximum additional flights to classify in this invocation")
    parser.add_argument("--timeout", type=int, default=600, help="seconds per Pi invocation")
    args = parser.parse_args()
    if args.batch_size < 1 or args.timeout < 1 or (args.limit is not None and args.limit < 1):
        parser.error("batch size, limit, and timeout must be positive")
    if model is not None and args.model != model:
        parser.error(f"{HERE.name} is configured for {model}; run the other model in its own directory")
    try:
        run(args)
    except KeyboardInterrupt:
        print("Interrupted. Rerun with the same settings to resume.", file=sys.stderr)
        return 130
    except (OSError, ValueError, RuntimeError, csv.Error, subprocess.TimeoutExpired) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
