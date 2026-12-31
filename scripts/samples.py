"""Build a private replay pool from the final split. Never check rows into git."""

import json
from pathlib import Path

import joblib
import pandas as pd

from ml.inference.scoring import probability, risk
from ml.training.data import FEATURES, ROOT, V
from ml.training.train import OUT, split

if __name__ == "__main__":
    report = json.loads((OUT / "metrics.json").read_text())
    b = joblib.load(OUT / (report["winner"] + ".joblib"))
    test = split(pd.read_parquet(ROOT / "card.parquet"))[-1].copy()
    test["group"] = [risk(p)[1] for p in probability(b, test[FEATURES].to_numpy())]
    print(test.groupby("group").size())
    samples = {}
    for key, g in test.groupby("group"):
        samples[key] = [
            dict(
                amount=r.Amount,
                seconds=r.Time,
                values=[getattr(r, k) for k in V],
                label=r.Class,
            )
            for r in g.sample(min(len(g), 2000), random_state=42).itertuples()
        ]
    Path("data/samples").mkdir(parents=True, exist_ok=True)
    Path("data/samples/replay.json").write_text(json.dumps(samples))
