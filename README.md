# FraudGuard AI

**Real-Time Financial Transaction Fraud Detection & Risk Intelligence Platform**

FraudGuard AI is a runnable card-risk investigation project. Fraud is rare enough that a classifier can achieve excellent accuracy while overlooking nearly every fraud. This project measures the trade-off between catching fraud and sending legitimate transactions for review, then makes individual decisions inspectable in a working dashboard.

![Risk dashboard with activity trends and transaction review](docs/dashboard.png)

## What you can do

- Predict from an anonymized feature vector, inspect its calibrated probability, save the event and review its SHAP contributions.
- Stream replays through Apache Kafka or use the single-process local fallback. Search by transaction, merchant or customer and filter by risk.
- Compare five classifiers and anomaly detectors, inspect false alarms and misses, and monitor amount drift and delayed label metrics.
- Export interval reports as CSV. Sign in as administrator to change risk bands and record confirmed outcomes.

**Demo boundary.** This is a replay of historical data. Merchant and customer names, associations and arrival times are simulated. The replay oversamples risky events. Dashboard flags are model predictions. No live bank, card processor or UPI network is connected. Keep demo mode private and never enter sensitive information.

## Start here

Use a fresh checkout on Linux x86-64 with Python 3.12, the system OpenMP runtime, Node 22.12+ with npm and Bash. Docker Engine with Compose v2 is needed for the full stack. Run commands in the repository root. Allow several minutes for the first training run.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements.lock
bash scripts/prepare.sh
```

With uv installed, `uv venv --python 3.12`, `source .venv/bin/activate` and `uv pip install -r backend/requirements.lock` are the equivalent environment setup used for verification. The preparation script generates private credentials, downloads the public card ZIP, profiles and cleans it, trains missing models and creates a local replay pool. It reuses the supplied trusted model files if present. If Kaggle requires authentication, save the authorized ZIP as `data/raw/card.zip` and rerun. See [dataset instructions](docs/datasets.md).

### Option A · Local demonstration

```bash
bash scripts/local.sh
```

This builds the UI, seeds an empty SQLite database and starts [FraudGuard AI](http://localhost:3000). Simulate uses direct processing in this mode. Use Ctrl+C to stop. The script preserves existing records. Rebuild with `npm --prefix frontend run build` after making UI changes.

### Option B · Kafka, Redis and PostgreSQL

Stop any other service on port 3000 or set HTTP_PORT to a free port. Use a separate database from any non-demo installation.

```bash
docker compose build api
docker compose up -d --no-build --wait
docker compose exec -T api python -m scripts.seed
docker compose ps
```

Open [the dashboard](http://localhost:3000) or [interactive API docs](http://localhost:3000/docs). The API and worker use the same built image. The local infrastructure ports bind to loopback. See [deployment and AWS instructions](docs/deployment.md) for the Cloud workspace port mapping, monitoring and shutdown.

### A two-minute walkthrough

1. Select **Fraud detection → High sample → Predict**. Inspect the probability, band and top contributors. Use **Show all features** for all 31.
2. Choose **Score & save**. Return to **Dashboard** and click the new transaction in the recent list.
3. Open **Live transactions → Start simulation**. Watch the table update, then stop the simulation. For the CLI version use `docker compose exec -T api python -m streaming.producer --count 20 --interval 1`.
4. Compare validation and test metrics on **Model performance**. Download the time series on **Fraud reports**.
5. Demo mode opens a guest session. To administer risk thresholds, sign out and sign in with username `admin` and the value of `ADMIN_PASSWORD` in your private .env. Credentials are generated per installation.

![Transaction details and signed model contributions](docs/transaction.png)

## Architecture

```mermaid
flowchart LR
    C[ULB card archive] --> D[Validation and features]
    D --> M[Temporal training and calibration]
    M --> L[MLflow runs]
    M --> B[Versioned model bundle]
    D --> S[Held-out replay pool]
    S --> P[Simulator]
    P --> K[Kafka]
    K --> W[Consumer]
    U[React console] <-->|REST and polling| A[FastAPI]
    A --> P
    A --> E[Scoring and SHAP]
    W --> E
    B --> E
    E --> Q[(PostgreSQL)]
    Q --> A
    A <--> R[(Redis)]
```

| Layer | Tools |
|---|---|
| Processing and EDA | Pandas, NumPy, Parquet, Matplotlib, Seaborn, Plotly |
| Modeling | scikit-learn, XGBoost, neural autoencoder, SHAP, MLflow |
| Serving | FastAPI, Pydantic, SQLAlchemy, psycopg, Argon2id, JWT |
| Events and storage | Apache Kafka, PostgreSQL, Redis, optional SQLite |
| Console | React, Vite, JavaScript, Tailwind CSS, Recharts |
| Operations | Docker, Compose, AWS EC2 runbook and S3 transfer helper |

## Evidence and limitations

The [ULB card dataset](https://www.kaggle.com/datasets/mlg-ulb/creditcardfraud) supplied 283,726 rows after exact deduplication. The [PaySim simulation](https://www.kaggle.com/datasets/ealaxi/paysim1) was separately processed and profiled. [IEEE-CIS](https://www.kaggle.com/c/ieee-fraud-detection) requires authorized access. Its adapter was checked with a schema fixture. Online inference uses only the card schema.

The selected **random forest** had the highest validation average precision, 0.8508. The chronological test window contained 42,561 rows with 52 positives.

| Test AP | Precision | Recall | F1 | True positives | False positives | Missed frauds |
|---:|---:|---:|---:|---:|---:|---:|
| 0.7720 | 84.78% | 75.00% | 0.7959 | 39 | 7 | 13 |

See the [full evaluation](docs/evaluation.md) for all five candidates, threshold selection, calibration limitations and convergence notes. The display bands of 0–30, 31–70 and 71–100 are example policy choices. The model decision threshold is learned independently. SHAP identifies influential inputs without confirming fraud.

## Development and tests

```bash
python -m pytest -q
cd frontend
npm ci
npm test
npm run build
cd ..
python tests/live.py http://127.0.0.1:3000
```

Run the final command against a disposable full demo stack. It checks all eight requested endpoints and verifies Kafka events in storage. For the browser flow, install Playwright in the Python environment and Chromium on PATH, then run `python tests/browser.py http://127.0.0.1:3000`. The browser test writes demo screenshots under docs and .local. Unit tests require the models and sample pool prepared earlier.

For development use `uvicorn backend.app.main:app --port 8100 --no-access-log` and `npm --prefix frontend run dev` in separate terminals. To connect the host to local Compose infrastructure, source `scripts/dev_env.sh` before starting Python. The Vite proxy forwards /api. The source tree separates backend/app, frontend/src, streaming, ml, notebooks, scripts, tests and docs.

To train again, stop serving the current files and run `RETRAIN=1 bash scripts/prepare.sh`, then `python scripts/model_report.py`. View tracking data with `mlflow ui --backend-store-uri sqlite:///mlflow.db --host 127.0.0.1 --port 5050`. Use a Jupyter kernel with the same dependencies for the five notebooks. Logs, data, generated credentials, models and local databases are excluded from Git.

## Further reading

[API reference](docs/api.md) · [Technical design](docs/technical.md) · [Data sources](docs/datasets.md) · [Deployment](docs/deployment.md) · [Phase and test log](docs/phases.md) · [Interview answers and resume](docs/interview.md)

Future work includes representative multi-month evaluation, cost-sensitive thresholds, feature and label lineage, automated rollback, database migrations, stronger access controls and load testing under realistic event rates.
