import joblib
import pytest

from backend.app.schemas.input import Policy
from ml.explainability.engine import engine
from ml.inference.scoring import features, probability, risk
from streaming.simulator import sample


@pytest.mark.parametrize(
    "p,level",
    [
        (0, "Low"),
        (0.30, "Low"),
        (0.31, "Medium"),
        (0.70, "Medium"),
        (0.71, "High"),
        (1, "High"),
    ],
)
def test_risk(p, level):
    assert risk(p)[1] == level


def test_chronology_and_selection():
    report = engine().report
    splits = list(report["splits"].values())
    assert all(a["end"] < b["start"] for a, b in zip(splits, splits[1:]))
    assert report["winner"] == max(
        report["models"], key=lambda k: report["models"][k]["validation"]["pr_auc"]
    )
    e, _ = sample("Low")
    for name in report["models"]:
        b = joblib.load("artifacts/" + name + ".joblib")
        assert 0 <= probability(b, features(e.values, e.seconds, e.amount))[0] <= 1


def test_explanations():
    lo, hi = engine().score([sample("Low")[0], sample("High")[0]], Policy())
    assert lo["risk_level"] == "Low" and hi["risk_level"] == "High"
    for row in (lo, hi):
        impacts = [f["impact"] for f in row["explanation"]]
        assert len(impacts) == 31 and abs(impacts[0]) == max(map(abs, impacts))
    assert (
        sum(f["impact"] for f in lo["explanation"])
        < 0
        < sum(f["impact"] for f in hi["explanation"])
    )


def test_isolation_calibration_preserves_ranking():
    bundle = joblib.load("artifacts/Isolation Forest.joblib")
    scores = bundle["calibrator"].predict_proba([[0.3], [0.5], [0.7]])[:, 1]
    assert scores[0] < scores[1] < scores[2]
