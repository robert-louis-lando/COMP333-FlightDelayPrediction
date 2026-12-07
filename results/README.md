# LLM results archive

This archive contains the feature-selected notebook holdout (`FSL`): [Sol's run](SOL/FSL/) and [Luna's run](LUNA/FSL/).

See the [feature-selected comparison summary](feature_selected_comparison.md) for the ML, Sol, and Luna scores, including binary and macro F1. Keep private answer keys out of this archive.

## Archive the feature-selected predictions

The `FSL` folders contain copies of the inputs and prompts. The resumable runners write predictions to `../blindTest/feature-selected/{sol,luna}/`; leave in-progress files there. After both runs finish, run this from the repo root to score and archive the complete outputs:

```bash
.venv/bin/python scripts/score_feature_selected_holdout.py && \
  cp ../blindTest/feature-selected/sol/predictions.csv \
     ../blindTest/feature-selected/sol/predictions.metadata.json results/SOL/FSL/ && \
  cp ../blindTest/feature-selected/luna/predictions.csv \
     ../blindTest/feature-selected/luna/predictions.metadata.json results/LUNA/FSL/
```
