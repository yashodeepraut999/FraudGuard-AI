"""Materialize a readable report from the active evaluation."""

import json
from pathlib import Path


def generate():
    d = json.loads(Path("artifacts/metrics.json").read_text())
    w = d["winner"]
    best = d["models"][w]
    report = [
        "# Card model evaluation",
        "",
        f"Version `{d['version']}` selected **{w}**. Validation average precision was {best['validation']['pr_auc']:.4f}. Its decision threshold was {best['threshold']:.6f}.",
        "",
        "## Chronological split",
        "",
        "| Window | Elapsed seconds | Rows | Fraud labels |",
        "|---|---|---:|---:|",
    ]
    for key, s in d["splits"].items():
        report.append(
            f"| {key} | {s['start']:.0f}–{s['end']:.0f} | {s['rows']:,} | {s['frauds']} |"
        )
    report.extend(
        [
            "",
            "## Selection protocol",
            "",
            "Sort by elapsed time and move tied timestamps together. Fit preprocessing on training rows only. For each configuration, score two forward folds with cut points at 50% and 75% of the training window. Use at most the last 50,000 preceding rows per fold to bound search time. Choose the larger mean average precision, then fit on the full training window.",
            "",
            "| Candidate | Search parameter | Mean fold AP by value | Selected |",
            "|---|---|---|---|",
        ]
    )
    for (name, m), param in zip(
        d["models"].items(),
        ["Depth", "C", "Depth", "Samples per tree", "Bottleneck width"],
    ):
        fold = " · ".join(f"{h} → {sum(v) / len(v):.4f}" for h, v in m["cv"].items())
        report.append(f"| {name} | {param} | {fold} | {m['chosen']} |")
    report.extend(
        [
            "",
            "Logistic regression and random forest use class weighting. XGBoost uses the square root of the negative-to-positive count ratio. Isolation Forest and the 31 → 24 → bottleneck → 24 → 31 neural autoencoder learn only from negatives. Their raw scores are negative isolation scores and log reconstruction MSE. Some autoencoder fits reached the 50-epoch cap, so convergence is uncertain.",
            "",
            "A separate calibration window fits a logistic sigmoid for each model. Select the validation threshold maximizing F1. Rank models by validation average precision, breaking ties by recall then precision. Test scores are descriptive and do not select the winner. Average precision is the stepwise PR-AUC convention. The confusion matrix is ordered TN, FP / FN, TP.",
        ]
    )
    for key in ("validation", "test"):
        report.extend(
            [
                "",
                "## " + key.title(),
                "",
                "| Model | AP | Recall | Precision | F1 | ROC-AUC | FPR | FNR | Brier | Matrix |",
                "|---|---:|---:|---:|---:|---:|---:|---:|---:|---|",
            ]
        )
        for name, m in d["models"].items():
            a = m[key]
            scores = " | ".join(
                f"{a[k]:.6f}"
                for k in [
                    "pr_auc",
                    "recall",
                    "precision",
                    "f1",
                    "roc_auc",
                    "fpr",
                    "fnr",
                    "brier",
                ]
            )
            report.append(f"| {name} | {scores} | {a['matrix']} |")
    (tn, fp), (fn, tp) = best["test"]["matrix"]
    report.extend(
        [
            "",
            "## Interpretation",
            "",
            f"The selected classifier caught {tp} frauds, missed {fn} and raised {fp} false alarms. The test prevalence was {100 * (tp + fn) / (tp + fn + tn + fp):.3f}%. Precision describes how often a flag was correct, while recall describes how often fraud was flagged.",
            "",
            "The best validation AP did not imply the best calibration. Inspect Brier scores, reliability and costs before setting an operating policy. Only 33 positives informed calibration. There are no customer keys for a person-level holdout, the original PCA transform is unavailable and the observation horizon is about two days. This cannot validate deployment to a bank.",
            "",
            "During development, an initial sigmoid on narrow Isolation Forest scores converged to a negative slope. Standardizing its scalar scores within the calibration window and tightening solver tolerance restored the expected ranking. This correction followed inspection of evaluation results. Treat that baseline as exploratory pending a fresh independent holdout. The winning model and decision rule were unchanged.",
            "",
            "The demo replays risk-enriched samples after evaluation. Never use its frequency, repeated outcomes or simulated customer aliases to estimate production performance. SHAP describes the fitted pre-calibration model. V1–V28 have no published business mapping.",
            "",
            "## Reproduction",
            "",
            "Run `RETRAIN=1 bash scripts/prepare.sh` then `python scripts/model_report.py`. The model run IDs and feature list are stored in `artifacts/metrics.json`.",
            "",
            "Processed Parquet SHA-256 `" + d["data_sha256"] + "`.",
        ]
    )
    Path("docs").mkdir(exist_ok=True)
    Path("docs/evaluation.md").write_text("\n".join(report) + "\n")


if __name__ == "__main__":
    generate()
