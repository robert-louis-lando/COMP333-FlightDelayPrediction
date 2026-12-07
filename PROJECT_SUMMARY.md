# COMP333 Flight Delay Prediction — Project Summary

This project builds a 2024 flight-and-weather dataset and uses it to study whether a flight **departs at least 15 minutes after its scheduled departure**. The binary target is the Bureau of Transportation Statistics (BTS) field `DepDel15`. It measures whether the flight left late, not whether it arrived late or whether weather caused the delay.

The repo contains a data pipeline, a notebook that compares four ways to prepare the data for the same neural network, and scripts and outputs for few-shot experiments with two language models, Sol and Luna. The notebook and the checked-in LLM predictions use **different protocols** and should not be scored against each other.

## Data pipeline

The pipeline combines two public sources: BTS monthly on-time records and airport metadata, and NOAA's Global Historical Climatology Network hourly (GHCNh) station inventory and observations. See [data/README.md](data/README.md) for the source links.

| Stage | What it does |
| --- | --- |
| Download and convert (`01`–`03`) | Download all 12 months of 2024 flights, the airport table, and the NOAA station inventory. Convert the tabular files to Parquet and combine the monthly flight files. |
| Filter and reduce (`04`–`05`) | Remove cancellations and diversions. Keep flights with a nonzero recorded weather delay or no recorded delay cause; drop flights with a recorded non-weather cause and no weather delay. Keep airport records active in 2024 and retain the columns needed downstream. |
| Choose origins and stations (`06`–`07`) | Count departures after filtering, keep the ten busiest **origin** airports and their flights, and rank each airport's three closest weather stations by geographic distance. This does not restrict destination airports. |
| Download and prepare weather (`08`–`10`) | Download 2024 reports from the nearest station with an available file, trying the next candidate if a file is missing. Combine the reports and keep measurements such as temperature, wind, visibility, pressure, and precipitation. |
| Integrate (`11`) | Convert NOAA timestamps from UTC to airport local time, applying 2024 daylight saving time where relevant. Attach the last station report from the flight's **actual departure hour**. Keep every flight in the top-ten subset, leaving weather fields null when no report matches. |

The main output is `data/staging/08_integrated/flights_airports_weather_2024.parquet`. The local build went from about **7.55 million** source flight records to **1.93 million** integrated rows. Source downloads and generated datasets live under `data/raw/` and `data/staging/` and are not tracked in Git.

## Machine-learning notebook

[notebooks/thirdtimesthecharm.ipynb](notebooks/thirdtimesthecharm.ipynb) trains a PyTorch feed-forward neural network on four versions of the integrated data:

| Variant | What changes |
| --- | --- |
| Raw baseline | Converts dates to day-of-year, encodes categories as integers, and fills missing values with zero. |
| Cleaned | Removes incomplete records and drops the sparse `wind_gust` and `wet_bulb_temperature` fields. |
| Transformed | Standardizes numeric columns, one-hot encodes categories, and breaks dates into month, day, and weekday. |
| Feature-selected | Drops descriptive and duplicate location fields to keep 13 predictors: actual departure time, seven weather measurements, two airport IDs, and three calendar fields. |

All four variants exclude `WeatherDelay` as a predictor and use a stratified random 80/20 train/test split on their eligible rows. Training uses a class-weighted loss to address imbalance and early stopping on validation average precision. The notebook compares training loss and reports binary and macro F1 at a 0.50 cutoff. Because cleaning changes which flights are eligible, the four variants do not necessarily evaluate on identical rows.

## Two LLM experiments

Both experiments use a handful of labeled examples (12: four delayed, eight not delayed). The [few-shot runner](scripts/run_fewshot_pi.py) sends unlabeled flights to Sol or Luna in batches, validates the returned probabilities, assigns classes at 0.50, and resumes from saved rows if interrupted.

| Protocol | Inputs and status |
| --- | --- |
| **December pre-departure (`FNL…`)** | 10,000 December flights with schedule information and origin/destination weather available by a cutoff one hour before scheduled departure. [Sol](results/SOL/) and [Luna](results/LUNA/) each have a checked-in feature CSV, labeled examples, prompt, prediction CSV, run notes, and metadata. Both runs are complete, but the predictions were **not scored**. |
| **Feature-selected retrospective (`FSL…`)** | A fixed 10,000-row sample from the notebook's feature-selected test split. The neural network and both LLMs receive the same 13 underlying predictors, including actual departure time and weather from that hour. The notebook exports the ML probabilities; the scorer verifies matching IDs before reading the answer key and reports average precision, plus precision, recall, binary F1, and macro F1 at 0.50. See the [completed three-way comparison](results/feature_selected_comparison.md). |

The [feature-selected holdout guide](notebooks/feature_selected_holdout.md) explains how to prepare the CSVs, run both LLMs, export the notebook's predictions, and score them. The holdout's answer key and source-row map are kept in ignored files separate from the LLM inputs. The neural network learns from its training fold; the LLMs get only the 12 examples, so matching the predictors does not mean matching the amount of training data.

## How to interpret the results

- **The notebook is retrospective.** Actual departure time isn't known when making a pre-departure forecast, and the last weather report in that hour can come after the flight has left. Neither the notebook nor the feature-selected comparison measures real-time forecasting performance.
- **The training population is restricted.** The pipeline selects flights using recorded delay causes and keeps only the ten busiest origins after filtering. Results on those rows do not necessarily generalize to all flights, airports, or years.
- **The December outputs are not a leaderboard.** They contain predictions, not accuracy measurements, and they cannot be passed to the feature-selected scorer as a substitute for `FSL…` predictions.

## Where to start

- **Rebuild the data:** From the repository root, install `pandas` and `pyarrow`, then run `python scripts/run_pipeline.py`. The runner executes the stages in order, reuses existing files by default, and stops if a step fails. See the [README](README.md) for stage-by-stage commands and `--force` behavior.
- **Train the models:** Open [the notebook](notebooks/thirdtimesthecharm.ipynb) in Jupyter, VS Code, or Colab after generating the integrated Parquet. It also uses NumPy, scikit-learn, PyTorch, Matplotlib, and Seaborn, and runs on CPU or a supported GPU.
- **Compare ML with the LLMs:** Follow [the holdout guide](notebooks/feature_selected_holdout.md). The supporting scripts prepare the holdout, run the few-shot batches through Pi with Codex authentication, and score the finalized predictions.
- **Review how the project was built:** [prompts/](prompts/) records prompts and decisions for pipeline implementation, notebook classification, and the LLM comparison. The code is under the [MIT license](LICENSE).
