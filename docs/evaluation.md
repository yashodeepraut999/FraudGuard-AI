# Card model evaluation

Version `d962ef193686` selected **Random Forest**. Validation average precision was 0.8508. Its decision threshold was 0.119882.

## Chronological split

| Window | Elapsed seconds | Rows | Fraud labels |
|---|---|---:|---:|
| training | 0–120392 | 170,235 | 342 |
| calibration | 120393–135551 | 34,043 | 33 |
| validation | 135552–151319 | 36,887 | 46 |
| test | 151320–172792 | 42,561 | 52 |

## Selection protocol

Sort by elapsed time and move tied timestamps together. Fit preprocessing on training rows only. For each configuration, score two forward folds with cut points at 50% and 75% of the training window. Use at most the last 50,000 preceding rows per fold to bound search time. Choose the larger mean average precision, then fit on the full training window.

| Candidate | Search parameter | Mean fold AP by value | Selected |
|---|---|---|---|
| XGBoost | Depth | 3 → 0.7177 · 6 → 0.7111 | 3 |
| Logistic Regression | C | 0.01 → 0.6646 · 1.0 → 0.6604 | 0.01 |
| Random Forest | Depth | 9 → 0.7363 · 16 → 0.7395 | 16 |
| Isolation Forest | Samples per tree | 128 → 0.1589 · 512 → 0.1559 | 128 |
| Autoencoder | Bottleneck width | 4 → 0.3054 · 10 → 0.4099 | 10 |

Logistic regression and random forest use class weighting. XGBoost uses the square root of the negative-to-positive count ratio. Isolation Forest and the 31 → 24 → bottleneck → 24 → 31 neural autoencoder learn only from negatives. Their raw scores are negative isolation scores and log reconstruction MSE. Some autoencoder fits reached the 50-epoch cap, so convergence is uncertain.

A separate calibration window fits a logistic sigmoid for each model. Select the validation threshold maximizing F1. Rank models by validation average precision, breaking ties by recall then precision. Test scores are descriptive and do not select the winner. Average precision is the stepwise PR-AUC convention. The confusion matrix is ordered TN, FP / FN, TP.

## Validation

| Model | AP | Recall | Precision | F1 | ROC-AUC | FPR | FNR | Brier | Matrix |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| XGBoost | 0.837035 | 0.739130 | 0.944444 | 0.829268 | 0.985376 | 0.000054 | 0.260870 | 0.000366 | [[36839, 2], [12, 34]] |
| Logistic Regression | 0.819553 | 0.652174 | 0.967742 | 0.779221 | 0.983936 | 0.000027 | 0.347826 | 0.000426 | [[36840, 1], [16, 30]] |
| Random Forest | 0.850771 | 0.760870 | 0.972222 | 0.853659 | 0.953132 | 0.000027 | 0.239130 | 0.000548 | [[36840, 1], [11, 35]] |
| Isolation Forest | 0.035467 | 0.500000 | 0.048832 | 0.088975 | 0.950240 | 0.012160 | 0.500000 | 0.001240 | [[36393, 448], [23, 23]] |
| Autoencoder | 0.201203 | 0.478261 | 0.400000 | 0.435644 | 0.961270 | 0.000896 | 0.521739 | 0.001178 | [[36808, 33], [24, 22]] |

## Test

| Model | AP | Recall | Precision | F1 | ROC-AUC | FPR | FNR | Brier | Matrix |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| XGBoost | 0.753136 | 0.634615 | 0.942857 | 0.758621 | 0.978224 | 0.000047 | 0.365385 | 0.000430 | [[42507, 2], [19, 33]] |
| Logistic Regression | 0.681103 | 0.576923 | 0.967742 | 0.722892 | 0.975651 | 0.000024 | 0.423077 | 0.000491 | [[42508, 1], [22, 30]] |
| Random Forest | 0.771971 | 0.750000 | 0.847826 | 0.795918 | 0.917536 | 0.000165 | 0.250000 | 0.000536 | [[42502, 7], [13, 39]] |
| Isolation Forest | 0.049008 | 0.461538 | 0.066482 | 0.116223 | 0.947025 | 0.007928 | 0.538462 | 0.001202 | [[42172, 337], [28, 24]] |
| Autoencoder | 0.313450 | 0.384615 | 0.512821 | 0.439560 | 0.933829 | 0.000447 | 0.615385 | 0.001056 | [[42490, 19], [32, 20]] |

## Interpretation

The selected classifier caught 39 frauds, missed 13 and raised 7 false alarms. The test prevalence was 0.122%. Precision describes how often a flag was correct, while recall describes how often fraud was flagged.

The best validation AP did not imply the best calibration. Inspect Brier scores, reliability and costs before setting an operating policy. Only 33 positives informed calibration. There are no customer keys for a person-level holdout, the original PCA transform is unavailable and the observation horizon is about two days. This cannot validate deployment to a bank.

During development, an initial sigmoid on narrow Isolation Forest scores converged to a negative slope. Standardizing its scalar scores within the calibration window and tightening solver tolerance restored the expected ranking. This correction followed inspection of evaluation results. Treat that baseline as exploratory pending a fresh independent holdout. The winning model and decision rule were unchanged.

The demo replays risk-enriched samples after evaluation. Never use its frequency, repeated outcomes or simulated customer aliases to estimate production performance. SHAP describes the fitted pre-calibration model. V1–V28 have no published business mapping.

## Reproduction

Run `RETRAIN=1 bash scripts/prepare.sh` then `python scripts/model_report.py`. The model run IDs and feature list are stored in `artifacts/metrics.json`.

Processed Parquet SHA-256 `dcd1c15dee22d87e4919343f157654ecf9499d99a21d1aa779023fae9e269cde`.
