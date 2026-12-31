# Dataset guide

Only the ULB schema drives online scoring. The other datasets have independent profiles and Parquet outputs. Combining their columns would change the meaning of the features.

| Source | Status and local location | Treatment |
|---|---|---|
| [ULB Credit Card Fraud Detection](https://www.kaggle.com/datasets/mlg-ulb/creditcardfraud) | Downloaded public archive to `data/raw/card.zip` | 284,807 observations, 492 original fraud labels. Removed 1,081 exact duplicates including the label. 283,726 rows and 473 fraud labels remain. |
| [PaySim](https://www.kaggle.com/datasets/ealaxi/paysim1) | Downloaded public archive to `data/raw/paysim1.zip` | 6,362,620 simulated mobile transfers, 8,213 positives. Preserve repeated events without a stable transaction key. Profile types and pre-transfer balances. |
| [IEEE-CIS competition](https://www.kaggle.com/c/ieee-fraud-detection) | Kaggle returned 401. Schema fixture tested only. | Use the labeled training transaction file. Keep the first occurrence of TransactionID. Preserve missing optional card fields and map missing ProductCD to unknown. Identity and test files are outside this adapter. |

## Acquisition

From the repository root in the project environment, run

```bash
python scripts/fetch.py card paysim1
python -m ml.training.data card
python -m ml.training.data paysim1
```

If Kaggle requires a browser session, download the archives after accepting the applicable terms and put them at the indicated paths. No credentials belong in this repository. For IEEE-CIS, sign in, accept competition terms and save the authorized archive or extracted CSV. Then run one of the following.

```bash
python -m ml.training.data ieee --path data/raw/ieee.zip
python -m ml.training.data ieee --path data/raw/train_transaction.csv
```

Each adapter writes a Parquet file, JSON profile, PNG density chart and interactive Plotly HTML under `data/processed/<name>.*`. PaySim processing loads the selected columns in memory. Use a machine with sufficient RAM, preferably 16 GB or more. All source, processed and replay paths are excluded from Git. Respect Kaggle terms and each dataset's license before any redistribution.

## Transformations and assumptions

- Validate required columns, reject missing required numbers and nonfinite values, enforce binary labels and nonnegative amounts and time. Sort stably by time. The card archive had no missing required values. Removing exact duplicates assumes those are redundant records. Distinct legitimate events could share all fields.
- Compute log(1 + amount) and a sine/cosine pair on a 24-hour cycle of elapsed seconds. PaySim steps are hours. ULB time is relative to the first record. Absolute local clock time is unknown.
- Flag amounts above Q3 + 1.5 × IQR for profiling. The card data has 31,685 such rows and PaySim has 338,078. Retain them for analysis. Distribution summaries are descriptive and never supply fitted transformations to the classifier.
- The card API expects V1–V28 in published PCA order. The source transform and original account details are unavailable. The frontend uses EUR as a demonstration display convention. It performs no currency conversion. Merchant and customer fields never enter the model.
- After evaluation, sample up to 2,000 low, medium and high rows per original band from the test period. Each replay draws with replacement. The default mixture targets 82%, 13% and 5% respectively when all are available. Source labels are stored only for unmodified replay events. Editing a form produces an unlabeled event. IDs, merchant names, timestamps and customer links are simulated. Threshold edits affect future scoring and can change the resulting band of a replay example.
