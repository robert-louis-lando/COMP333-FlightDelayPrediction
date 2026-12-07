# LLM results archive

| Run | Sol | Luna |
| --- | --- | --- |
| `FNL` — December pre-departure holdout | [SOL/FNL](SOL/FNL/) | [LUNA/FNL](LUNA/FNL/) |
| `FSL` — feature-selected notebook holdout | [SOL/FSL](SOL/FSL/) | [LUNA/FSL](LUNA/FSL/) |

See the [feature-selected comparison summary](feature_selected_comparison.md) for the ML, Sol, and Luna scores, including binary and macro F1.

The runs use different flights and predictors. The feature-selected scorer accepts only `FSL` predictions. Keep private answer keys out of this archive.

## Archive the feature-selected predictions

The `FSL` folders contain copies of the inputs and prompts. The resumable runners write predictions to `../blindTest/feature-selected/{sol,luna}/`; leave in-progress files there. After both runs finish, run this from the repo root to score and archive the complete outputs:

```bash
.venv/bin/python scripts/score_feature_selected_holdout.py && \
  cp ../blindTest/feature-selected/sol/predictions.csv \
     ../blindTest/feature-selected/sol/predictions.metadata.json results/SOL/FSL/ && \
  cp ../blindTest/feature-selected/luna/predictions.csv \
     ../blindTest/feature-selected/luna/predictions.metadata.json results/LUNA/FSL/
```
