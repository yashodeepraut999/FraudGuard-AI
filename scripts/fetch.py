"""Fetch public Kaggle archives. IEEE requires user acceptance of competition rules."""

import sys
import zipfile
from pathlib import Path

import requests

DATA = {"card": "mlg-ulb/creditcardfraud", "paysim1": "ealaxi/paysim1"}
for dataset in sys.argv[1:] or ["card"]:
    target = Path(f"data/raw/{dataset}.zip")
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.is_file() and zipfile.is_zipfile(target):
        print("Found", target)
        continue
    url = "https://www.kaggle.com/api/v1/datasets/download/" + DATA[dataset]
    temp = target.with_suffix(".part")
    with (
        requests.get(url, stream=True, timeout=120) as response,
        temp.open("wb") as out,
    ):
        response.raise_for_status()
        for chunk in response.iter_content(1024 * 1024):
            out.write(chunk)
    if not zipfile.is_zipfile(temp):
        raise ValueError(
            f"Kaggle did not return a ZIP. Download {DATA[dataset]} manually to {target}"
        )
    temp.replace(target)
    print("Saved", target)
