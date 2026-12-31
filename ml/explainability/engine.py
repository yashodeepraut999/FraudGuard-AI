import json
from functools import lru_cache
from pathlib import Path

import joblib
import numpy as np
import shap

from ml.inference.scoring import features, probability, raw, risk
from ml.training.data import FEATURES


class Engine:
    def __init__(self, directory=Path("artifacts")):
        self.report = json.loads((directory / "metrics.json").read_text())
        self.name = self.report["winner"]
        self.version = self.report["version"]
        self.bundle = joblib.load(directory / (self.name + ".joblib"))
        model = self.bundle["model"]
        if self.name in ("XGBoost", "Random Forest"):
            self.explainer = shap.TreeExplainer(model)
        elif self.name == "Logistic Regression":
            self.explainer = shap.LinearExplainer(model, self.bundle["background"])
        else:
            self.explainer = shap.PermutationExplainer(
                lambda x: raw(self.name, model, x), self.bundle["background"], seed=42
            )

    def score(self, events, policy):
        x = np.stack([features(e.values, e.seconds, e.amount) for e in events])
        p = probability(self.bundle, x)
        scaled = self.bundle["scaler"].transform(x)
        vals = self.explainer(scaled).values
        if vals.ndim == 3:
            vals = vals[:, :, 1]
        results = []
        for row, prob, sh in zip(x, p, vals):
            score, level = risk(prob, policy.low, policy.medium)
            exp = [
                dict(feature=FEATURES[i], value=float(row[i]), impact=float(sh[i]))
                for i in np.argsort(-abs(sh))
            ]
            results.append(
                dict(
                    probability=float(prob),
                    risk_score=score,
                    risk_level=level,
                    prediction=bool(prob >= self.bundle["threshold"]),
                    explanation=exp,
                    version=self.version,
                )
            )
        return results


@lru_cache
def engine():
    return Engine()
