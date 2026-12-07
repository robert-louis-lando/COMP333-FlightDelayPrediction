# Feature-selected holdout: ML vs. Sol and Luna

The feature-selected PyTorch model from section 6 of [`thirdtimesthecharm.ipynb`](../notebooks/thirdtimesthecharm.ipynb), Sol, and Luna predicted the same **10,000 held-out flights** (`FSL00001`–`FSL10000`) using the same 13 underlying predictors. The positive class (`DepDel15 = 1`) means the flight departed at least 15 minutes late. There were **675 positives (6.75%)**.

| Model | Average precision | Binary F1 @ 0.50 | Macro F1 @ 0.50 | Precision @ 0.50 | Recall @ 0.50 |
| --- | ---: | ---: | ---: | ---: | ---: |
| ML | **0.2952** | **0.2337** | 0.5275 | 0.1422 | **0.6548** |
| [Sol](SOL/FSL/) | 0.1378 | 0.1470 | **0.5509** | **0.2229** | 0.1096 |
| [Luna](LUNA/FSL/) | 0.0851 | 0.0594 | 0.5090 | 0.1497 | 0.0370 |

**Binary F1** measures F1 for the delayed class. **Macro F1** calculates F1 separately for delayed and non-delayed flights, then averages them equally. These scores are for the 10,000-flight subset, not the notebook's full test split.

**ML led on average precision and binary F1. Sol led on macro F1** because its higher F1 for non-delayed flights offset its lower F1 for delayed flights. Sol's delay flags were more precise than ML's at 0.50, but Sol caught only **11.0%** of actual delays versus **65.5%** for ML. Luna caught **3.7%**. For context, a ranking with no predictive signal has an average-precision baseline of approximately **0.0675**, the positive-class rate.

This is a **retrospective** comparison: the features include actual departure time and weather from that hour, so the scores don't measure pre-departure forecast performance. The neural network fit on its training fold; each LLM got 12 labeled examples in its prompt. The December `FNL` runs are not included.

## Reproduce the scores

From the repo root, with the notebook's `ml_predictions.csv` export and the private answer key available locally (see the [holdout guide](../notebooks/feature_selected_holdout.md)):

```bash
.venv/bin/python scripts/score_feature_selected_holdout.py \
  --sol results/SOL/FSL/predictions.csv \
  --luna results/LUNA/FSL/predictions.csv
```
