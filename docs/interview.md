# Interview guide

## A 45-second explanation

I built FraudGuard AI to investigate how an imbalanced classifier behaves after it leaves a notebook. I compared five models on time-ordered card data and kept calibration separate from model selection. The selected random forest flagged 39 of 52 frauds with seven false alarms in a later 42,561-row window. I served it through FastAPI, streamed replay events through Kafka, and stored predictions and SHAP contributions in PostgreSQL. Analysts can inspect a flag, enter a verified outcome and compare current patterns with historical data. The stream is a simulation, so I would need fresh labeled data and business costs to validate a real deployment.

## Questions and answers

**Why avoid accuracy?** Predicting every test event as legitimate would give about 99.88% accuracy while missing all 52 frauds. Average precision rewards useful ranking across thresholds. Precision and recall describe the chosen operating point.

**Why did the forest win?** It achieved the highest validation AP, 0.8508. Its test recall of 75% came with seven false positives. XGBoost produced fewer false positives but missed six additional frauds. A real investigation cost model could justify a different operating point.

**Where could leakage occur?** Random splitting could mix future activity into training. Scaling, tuning, calibration and threshold selection each use restricted windows. PaySim post-transfer balances are excluded. The supplied PCA transformation cannot be audited from the public card file.

**How does the autoencoder work?** A multilayer perceptron maps 31 standardized inputs through a narrow hidden layer and reconstructs them. It trains on negative examples. High reconstruction error indicates atypical behavior. Novelty is an imperfect surrogate for fraud.

**Why calibrate?** A weighted model's output may misstate prevalence. A sigmoid on a separate window maps scores to probability estimates. With just 33 positives available, reliability is uncertain. Collect more representative labels, inspect a reliability diagram and assess Brier score and expected costs.

**What does V14 mean?** It is an anonymized principal component. A positive SHAP contribution raises the forest output relative to its baseline. I cannot map it to a country, account or behavior from these data.

**Why might a low-risk row trigger an alert?** Risk bands are configurable display policy. The decision rule was chosen separately by validation F1. A score of 20 can exceed that rule while remaining in the default low band.

**What happens on a consumer crash?** The worker commits the offset after the transaction commits. A replay after a crash hits the transaction key constraint and leaves the existing prediction intact. Retain failed offsets and investigate dead-letter diagnostics.

**How do you distinguish drift from lower accuracy?** A changed histogram or amount PSI indicates a distribution shift. Measure precision and recall on reliable labels after the outcome delay and check for sampling bias. Replayed data deliberately distort prevalence.

**What would you change before going live?** Define a production feature contract, gather representative data, evaluate by time and customer, validate calibration, add model approval, secure the broker, benchmark end-to-end latency, and test recoverability and rollback.

## Resume bullets

- Built a fraud scoring platform using Python, FastAPI, React, Kafka, Redis and PostgreSQL with individual SHAP explanations and an analyst feedback workflow.
- Compared five models on 283,726 deduplicated card transactions using chronological splits and MLflow. Achieved 0.772 test average precision, 84.8% precision and 75% recall with a calibrated random forest.
- Verified replay ingestion, persistence, access control and dashboard updates using automated Python, React and Chromium tests. Packaged the application with Docker Compose.
