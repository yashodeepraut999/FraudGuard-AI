# Technical design and operating boundaries

## Components

The Vite application talks to FastAPI at the same origin. During development Vite proxies /api to port 8100. In a production build FastAPI mounts the static assets after the API routes. Hash navigation supports refreshing a transaction URL. The console polls the monitor every three seconds and the overview every five seconds. This is near-real-time display with no latency guarantee.

The API and Kafka worker use one prediction implementation. A process loads the selected bundle and TreeExplainer once, constructs 31 numeric inputs, applies the training scaler, predicts and calibrates. The selected forest emits class-one vote probabilities. Its sigmoid uses a clipped log-odds transform. The SHAP chart decomposes the forest output before that sigmoid. Global importance comes from tree impurity reductions and can favor certain feature types.

A score is the nearest integer to 100 times calibrated probability, with half points rounded up. Default ranges are 0–30 low, 31–70 medium and 71–100 high. Administrators can change them without rewriting historical scores. A model flag uses the frozen threshold from validation, approximately 12% for this version. A low-band row can therefore be flagged. Either a flag or a high band creates one alert. Known labels are separate. No automated decline, block or refund is performed.

## Storage and event delivery

PostgreSQL persists users, transactions, model_versions, fraud_predictions, fraud_alerts, audit_logs and settings. A transaction ID is unique and is also the prediction key. Each prediction references a version. An alert references a prediction. Indexes cover customer, timestamps, risk, decision and alert status. The ingestion service flushes parents before children and commits the entire batch atomically. SQLite enables foreign keys for the single-process fallback. Schema creation handles an empty database. Introduce versioned migrations before evolving existing tables.

The simulator sends JSON containing event and optional label to the three-partition fraudguard.transactions topic. Keys are transaction IDs. Only demo mode uses the supplied replay label. Manual offset commits occur after storage. A crash between SQL and Kafka commits can produce redelivery. A duplicate ID leaves the original row intact. This is at-least-once delivery with database deduplication. Invalid payloads produce partition and offset diagnostics on fraudguard.transactions.rejected. Database or delivery failures stop the worker before committing, allowing Compose to restart it. This single-broker demo lacks cross-machine redundancy.

## Monitoring

The overview aggregates transactions in the selected window and compares them with an equally long preceding window. The high-risk navigation badge follows that selected window. The dedicated review list defaults to all history. Redis caches summaries for five seconds with a revision increment on new activity. Reads fall back to SQL if Redis is unavailable. Keep the cache dedicated to this database.

The model page compares amount frequencies to training deciles with population stability index, the sum of (current proportion minus reference proportion) times log(current / reference). Empty observed proportions use a small positive floor. Review the probability histogram, flag rate by interval and precision and recall on rows with known outcomes. Missing denominators display a dash. Replay samples are repeated and enriched. Production monitoring needs representative data, delayed-label reconciliation, error budgets and cohort-specific investigation. Consider materialized rollups for large windows because this demo aggregates selected rows in process.

## Security and operations

Passwords are Argon2id hashes. JWTs expire after four hours, checks include the current account role, and admin changes create audit rows. The frontend keeps the bearer token in session storage. Sign-out clears it locally. The first startup uses the generated admin password only when creating a new account. Changing .env later does not reset an existing password.

Demo mode allows anyone reaching the app to obtain a guest token, read the shared demo database, score events and submit simulations. Keep it on a trusted private network with fictional identifiers. Never connect it to live transaction data. Disable demo mode on a separate clean database for a restricted installation. Use HTTPS, secure secret storage, rate limiting, authentication at the edge, restricted Kafka and Redis access, database roles with minimal grants, encrypted storage, backups and incident procedures before considering sensitive workloads. Do not load untrusted joblib files. A serialized estimator can run code at load time.
