import numpy as np
from scipy.special import logit

from ml.training.data import engineer


def features(values, seconds, amount):
    return np.array([*values, *engineer(seconds, amount).values()], dtype=float)


def raw(name, model, x):
    if name == "Autoencoder":
        return np.log1p(np.mean((model.predict(x) - x) ** 2, axis=1))
    if name == "Isolation Forest":
        return -model.score_samples(x)
    if name == "Logistic Regression":
        return model.decision_function(x)
    if name == "XGBoost":
        return model.predict(x, output_margin=True)
    return logit(np.clip(model.predict_proba(x)[:, 1], 1e-6, 1 - 1e-6))


def probability(bundle, x):
    scaled = bundle["scaler"].transform(np.atleast_2d(x))
    score = raw(bundle["name"], bundle["model"], scaled)
    return bundle["calibrator"].predict_proba(score[:, None])[:, 1]


def risk(p, low=30, medium=70):
    score = int(np.floor(100 * p + 0.5))
    return score, "Low" if score <= low else "Medium" if score <= medium else "High"
