"""Reproducible card model comparison. Run from the repository root."""

import hashlib
import json
import os
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score
from sklearn.neural_network import MLPRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier

from ml.evaluation.metrics import cutoff, evaluate
from ml.inference.scoring import probability, raw
from ml.training.data import FEATURES, ROOT

OUT = Path("artifacts")
SEED = 42
GRID = {
    "XGBoost": [3, 6],
    "Logistic Regression": [0.01, 1.0],
    "Random Forest": [9, 16],
    "Isolation Forest": [128, 512],
    "Autoencoder": [4, 10],
}


def split(frame, ratios=(0.60, 0.72, 0.85)):
    boundaries = [
        0,
        *[
            int(frame.Time.searchsorted(frame.Time.iloc[int(len(frame) * r)]))
            for r in ratios
        ],
        len(frame),
    ]
    return [frame.iloc[i:j] for i, j in zip(boundaries, boundaries[1:])]


def fit(name, h, x, y):
    if name == "XGBoost":
        model = XGBClassifier(
            n_estimators=130,
            max_depth=h,
            learning_rate=0.09,
            tree_method="hist",
            scale_pos_weight=np.sqrt((y == 0).sum() / y.sum()),
            subsample=0.9,
            n_jobs=2,
            random_state=SEED,
        )
    elif name == "Random Forest":
        model = RandomForestClassifier(
            n_estimators=64,
            max_depth=h,
            class_weight="balanced_subsample",
            random_state=SEED,
            n_jobs=2,
            max_samples=0.65,
        )
    elif name == "Logistic Regression":
        model = LogisticRegression(
            C=h, class_weight="balanced", max_iter=500, random_state=SEED
        )
    elif name == "Isolation Forest":
        return IsolationForest(
            n_estimators=100, max_samples=h, random_state=SEED, n_jobs=2
        ).fit(x[y == 0])
    else:
        clean = x[y == 0]
        return MLPRegressor(
            hidden_layer_sizes=(24, h, 24),
            activation="relu",
            batch_size=512,
            max_iter=50,
            early_stopping=True,
            tol=0.002,
            n_iter_no_change=4,
            random_state=SEED,
        ).fit(clean, clean)
    return model.fit(x, y)


def xy(frame):
    return frame[FEATURES].to_numpy(), frame.Class.to_numpy()


def tune(train, name):
    scores = {}
    # Expanding windows, equal timestamps stay together. Cap search cost on large frames.
    folds = split(train, (0.50, 0.75))
    for h in GRID[name]:
        values = []
        for i in (1, 2):
            x, y = xy(pd.concat(folds[:i]).tail(50000))
            vx, vy = xy(folds[i])
            scaler = StandardScaler().fit(x)
            model = fit(name, h, scaler.transform(x), y)
            values.append(
                float(
                    average_precision_score(vy, raw(name, model, scaler.transform(vx)))
                )
            )
        scores[h] = values
    return max(scores, key=lambda k: np.mean(scores[k])), scores


def calibrate(name, z, y):
    # Narrow anomaly scores can meet the default gradient stopping criterion
    # before the sigmoid learns a meaningful slope on the rare class.
    if name == "Isolation Forest":
        calibrator = make_pipeline(
            StandardScaler(), LogisticRegression(C=1000, max_iter=500, tol=1e-9)
        )
    else:
        calibrator = LogisticRegression(C=1000, max_iter=500)
    return calibrator.fit(z[:, None], y)


def train():
    OUT.mkdir(exist_ok=True)
    import mlflow

    mlflow.set_tracking_uri(os.getenv("MLFLOW_TRACKING_URI", "sqlite:///mlflow.db"))
    mlflow.set_experiment("FraudGuard Cards")
    file = ROOT / "card.parquet"
    frame = pd.read_parquet(file)
    train, cal, val, test = split(frame)
    x, y = xy(train)
    scaler = StandardScaler().fit(x)
    cx, cy = xy(cal)
    vx, vy = xy(val)
    tx, ty = xy(test)
    report = {
        "features": FEATURES,
        "data_sha256": hashlib.sha256(file.read_bytes()).hexdigest(),
        "splits": {
            k: dict(
                rows=len(f),
                frauds=int(f.Class.sum()),
                start=float(f.Time.min()),
                end=float(f.Time.max()),
            )
            for k, f in zip(
                ["training", "calibration", "validation", "test"],
                [train, cal, val, test],
            )
        },
        "models": {},
    }
    print(report["splits"], flush=True)
    for name in GRID:
        h, cv = tune(train, name)
        print(name, cv, flush=True)
        model = fit(name, h, scaler.transform(x), y)
        z = raw(name, model, scaler.transform(cx))
        calibrator = calibrate(name, z, cy)
        bundle = dict(
            model=model,
            scaler=scaler,
            calibrator=calibrator,
            name=name,
            background=scaler.transform(x[:2000:100]),
        )
        vp = probability(bundle, vx)
        t = cutoff(vy, vp)
        bundle["threshold"] = t
        path = OUT / (name + ".joblib")
        joblib.dump(bundle, path, compress=3)
        with mlflow.start_run(run_name=name) as run:
            mlflow.log_params({k: str(v) for k, v in model.get_params().items()})
            mlflow.log_params(
                dict(seed=SEED, dataset_hash=report["data_sha256"], threshold=t)
            )
            metrics = evaluate(vy, vp, t)
            mlflow.log_metrics(
                dict(
                    train_ap=average_precision_score(y, probability(bundle, x)),
                    cv_ap=np.mean(cv[h]),
                    **{
                        "validation_" + k: v
                        for k, v in metrics.items()
                        if k != "matrix"
                    },
                )
            )
            mlflow.log_artifact(str(path))
            report["models"][name] = dict(
                validation=metrics, threshold=t, cv=cv, chosen=h, run=run.info.run_id
            )

    def rank(n):
        m = report["models"][n]["validation"]
        return (m["pr_auc"], m["recall"], m["precision"])

    winner = max(GRID, key=rank)
    report["winner"] = winner
    report["version"] = report["models"][winner]["run"][:12]
    for name, entry in report["models"].items():
        bundle = joblib.load(OUT / (name + ".joblib"))
        entry["test"] = evaluate(ty, probability(bundle, tx), entry["threshold"])
        with mlflow.start_run(run_id=entry["run"]):
            mlflow.log_metrics(
                {"test_" + k: v for k, v in entry["test"].items() if k != "matrix"}
            )
            mlflow.set_tag("selected", str(name == winner))
            mlflow.log_dict(entry, "evaluation.json")
        if name == winner:
            edges = np.unique(np.quantile(train.Amount, np.arange(1, 10) / 10))
            report["amount_edges"] = edges.tolist()
            report["amount_reference"] = (
                np.histogram(train.Amount, [-np.inf, *edges, np.inf])[0] / len(train)
            ).tolist()
            report["importance"] = dict(
                zip(
                    FEATURES,
                    map(
                        float,
                        getattr(
                            bundle["model"],
                            "feature_importances_",
                            np.abs(
                                getattr(
                                    bundle["model"],
                                    "coef_",
                                    np.zeros((1, len(FEATURES))),
                                )[0]
                            ),
                        ),
                    ),
                )
            )
    (OUT / "metrics.json").write_text(json.dumps(report, indent=2))
    print(winner, report["models"][winner], flush=True)


if __name__ == "__main__":
    train()
