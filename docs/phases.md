# Development and verification record

The following record groups the implementation, generated outputs and checks by phase. All paths are relative to the repository. Local model bundles, source data, logs and secrets are deliberately outside Git.

| Phase | Work and files | Observed result | Next step |
|---|---|---|---|
| 1 · Setup | .gitignore, .env.example, backend/requirements.txt, backend/requirements.lock, frontend/package.json, frontend/package-lock.json, scripts/configure.py, data directory markers | New Git main branch. Python 3.12.14, Node 24.22.3 and Docker 29.9.2 available. Locked dependencies installed. | Retrieve card archive. |
| 2 · Ingestion | scripts/fetch.py, ml/training/data.py, tests/test_data.py, notebooks/02_data_preprocessing.ipynb | Both public archives downloaded. 283,726 card and 6,362,620 PaySim rows written to Parquet. Three data tests passed after fixing the IEEE fixture shape. IEEE-CIS download returned 401. | Inspect class skew and missing data. |
| 3 · EDA | notebooks/01_data_exploration.ipynb and data/processed/{card,paysim1}.{json,png,html} | Generated six report files. Card profile recorded 473 positives and zero missing required values. | Define features shared with inference. |
| 4 · Features | ml/inference/scoring.py, notebooks/03_feature_engineering.ipynb | Training and serving feature vectors agreed. Time ties kept together. Preprocessing fitted on preceding windows only. | Tune candidates. |
| 5 · Training | ml/training/train.py, notebooks/04_model_training.ipynb, scripts/prepare.sh, five artifacts/*.joblib files | Five estimators trained on card data, each with two configurations and two forward folds. A repeat run matched the reported test AP of all five within 1e-8. Some autoencoder fits reached 50 epochs. | Select by validation AP. |
| 6 · Evaluation | ml/evaluation/metrics.py, ml/explainability/engine.py, scripts/model_report.py, tests/test_models.py, notebooks/05_model_evaluation.ipynb, artifacts/metrics.json, docs/evaluation.md | Random forest selected. Nine scoring and model tests passed including all six band boundaries. Fixed the narrow-score sigmoid for Isolation Forest. SHAP checks allow an individual row to have all contributions of the same sign. | Expose the frozen bundle. |
| 7 · API | backend/app/main.py, api/routes.py, schemas/input.py, core/auth.py and core/config.py under backend/app | Auth and all eight requested routes checked on a running service. Observed 201 creation, 409 duplicate, and 200 retrieval. Negative tests cover 401, 403, 404 and 422. | Exercise durable storage. |
| 8 · Storage | backend/app/models/tables.py, database/session.py, services/transactions.py under backend/app, scripts/seed.py, backend/tests/test_api.py | PostgreSQL received 3,411 seed events. Confirmed distinct sandbox and Kafka rows. Five API and database tests passed on isolated SQLite. Probability equality uses numerical tolerance. | Connect the broker. |
| 9 · Streaming | streaming/producer.py, streaming/consumer.py, streaming/simulator.py, scripts/samples.py, scripts/dev_env.sh, tests/live.py | Fixed Kafka volume ownership. Latest live test sent two high-band events through the broker. Both were scored and persisted, with alert lookup verified. Consumer tests cover duplicate and malformed messages. | Display scores. |
| 10 · Console | frontend/index.html, vite.config.js, src/App.jsx, src/style.css, src/components/Common.jsx, src/pages/{Dashboard,Operations,Intelligence}.jsx, src/services/api.js and src/hooks/useData.js under frontend | Production build passed. Desktop and mobile rendering verified in Chromium. Sign-out, login, ten requested screens, risk review and theme controls exercised. | Verify monitoring and tracking. |
| 11 · Monitoring | backend/app/services/analytics.py, tracking code in ml/training/train.py, local mlflow.db and mlruns | Five active comparison runs each have 18 logged metrics. Six finished runs include the superseded isolation baseline. Verified Redis revision changes, label feedback, PSI and prediction distribution paths. | Package the services. |
| 12 · Containers | Dockerfile, .dockerignore, docker-compose.yml, scripts/preview.py, scripts/local.sh | Multi-stage build passed with a temporary Cloud build trust mount. Compose wait completed. API, PostgreSQL, Redis, broker and worker ran. Storage initialization exited successfully. | Exercise both launch modes. |
| 13 · Verification | frontend/src/components/Common.test.jsx, tests/browser.py, tests/review.py, tests/live.py and Python suites above | 18 pytest and 3 Vitest tests passed. Live API, Chromium dashboard, CSV export, admin controls and a second fresh SQLite demonstration passed. All five notebook files validated and their code cells executed. | Check deployment prerequisites. |
| 14 · Deployment preparation | docs/deployment.md, scripts/aws_artifacts.sh, tests/test_deployment.py | Shell syntax and offline upload argument checks passed. No connected AWS credentials. No real S3 transfer or EC2 deployment performed. | Use the AWS runbook only in an authorized account. |
| 15 · Handoff | README.md, docs/{technical,datasets,api,interview,phases}.md, docs/{dashboard,transaction}.png | Captured running UI, checked file links and Git exclusions. Local handoff includes trained models separately from tracked source. | Review the demo, then evaluate on fresh representative data before considering real-world use. |

## Repeatable checks

From the root, activate the prepared Python environment and run

```bash
python -m pytest -q
npm --prefix frontend test
npm --prefix frontend run build
docker compose config --quiet
python tests/live.py http://127.0.0.1:3000
python tests/browser.py http://127.0.0.1:3000
python tests/review.py
```

The last three checks require a disposable demo installation. The live API check requires Kafka. The last two use Chromium and the Python Playwright package. The review script uses port 3000 and the generated admin credentials. It resubmits unchanged thresholds. The browser script writes screenshots. The check waits for the saved transaction URL before querying the dashboard. A restarted broker consumer can take several seconds to receive partition assignments.

The Python suite emits a Starlette TestClient deprecation warning from its AnyIO dependency. The current checks cover a single local machine. No load, disaster recovery, external banking integration, IEEE-CIS training, AWS execution or regulated security assessment was performed.
