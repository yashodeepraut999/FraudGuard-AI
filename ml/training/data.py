"""Standardize independent datasets. No population statistics are fitted here."""

import argparse
import json
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

V = [f"V{i}" for i in range(1, 29)]
FEATURES = V + ["log_amount", "hour_sin", "hour_cos"]
ROOT = Path("data/processed")
SCHEMAS = {
    "card": ["Time", "Amount", "Class", *V],
    "paysim1": [
        "step",
        "amount",
        "isFraud",
        "type",
        "nameOrig",
        "nameDest",
        "oldbalanceOrg",
        "oldbalanceDest",
    ],
    "ieee": [
        "TransactionDT",
        "TransactionAmt",
        "isFraud",
        "TransactionID",
        "ProductCD",
        "card1",
        "card2",
    ],
}


def read(name, path):
    columns = SCHEMAS[name]
    if zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as archive:
            file = next(
                n
                for n in archive.namelist()
                if n.endswith("train_transaction.csv" if name == "ieee" else ".csv")
            )
            with archive.open(file) as src:
                return pd.read_csv(src, usecols=columns)
    return pd.read_csv(path, usecols=columns)


def engineer(t, amount):
    angle = np.asarray(t) * (2 * np.pi / 86400)
    return dict(
        log_amount=np.log1p(amount), hour_sin=np.sin(angle), hour_cos=np.cos(angle)
    )


def clean(name, df):
    required = SCHEMAS[name]
    if missing := set(required) - set(df):
        raise ValueError(f"Missing columns: {sorted(missing)}")
    t, a, y = required[:3]
    df = df[required].rename(columns={t: "Time", a: "Amount", y: "Class"})
    for col in ["Time", "Amount", "Class"] + (V if name == "card" else []):
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df = df.replace([np.inf, -np.inf], np.nan)
    before = len(df)
    df = df.dropna(subset=["Time", "Amount", "Class"] + (V if name == "card" else []))
    if not df.Class.isin([0, 1]).all() or df.Amount.lt(0).any() or df.Time.lt(0).any():
        raise ValueError("Expected binary labels, nonnegative amount and time")
    rejected = before - len(df)
    if name == "card":
        df = df.drop_duplicates()
    if name == "ieee":
        df = df.drop_duplicates("TransactionID")
        df["ProductCD"] = df.ProductCD.fillna("unknown")
    if name == "paysim1":
        df["Time"] = df.Time * 3600
        df["type"] = df.type.fillna("unknown")
    df = df.sort_values("Time", kind="stable").reset_index(drop=True)
    df["Class"] = df.Class.astype("int8")
    for k, v in engineer(df.Time, df.Amount).items():
        df[k] = v
    return df, dict(
        raw=before,
        rejected_missing=rejected,
        duplicates=before - rejected - len(df),
        rows=len(df),
        positives=int(df.Class.sum()),
        missing_by_column=df.isna().sum().to_dict(),
    )


def report(name, df, stats):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import plotly.express as px
    import seaborn as sns

    path = ROOT / name
    q1, q3 = df.Amount.quantile([0.25, 0.75])
    stats.update(
        upper_iqr_outliers=int((df.Amount > q3 + 1.5 * (q3 - q1)).sum()),
        amount=df.Amount.describe().to_dict(),
    )
    path.with_suffix(".json").write_text(json.dumps(stats, indent=2))
    agg = (
        df.groupby(df.Time.floordiv(3600).rename("Elapsed hour"))
        .Class.agg(["sum", "size"])
        .reset_index()
    )
    px.line(
        agg,
        x="Elapsed hour",
        y=["sum", "size"],
        log_y=True,
        title=f"{name} • positives and total volume",
    ).write_html(str(path) + ".html")
    fig, ax = plt.subplots(figsize=(8, 4))
    sns.histplot(
        data=df.sample(min(len(df), 150000), random_state=42),
        x="log_amount",
        hue="Class",
        stat="density",
        common_norm=False,
        bins=50,
        ax=ax,
    )
    fig.tight_layout()
    fig.savefig(str(path) + ".png")
    plt.close(fig)


def process(name, path):
    ROOT.mkdir(parents=True, exist_ok=True)
    df, stats = clean(name, read(name, path))
    df.to_parquet(ROOT / f"{name}.parquet", index=False)
    report(name, df, stats)
    print(stats)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("name", choices=list(SCHEMAS), nargs="?", default="card")
    p.add_argument("--path")
    args = p.parse_args()
    process(args.name, args.path or f"data/raw/{args.name}.zip")
