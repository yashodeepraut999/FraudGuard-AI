"""Replay anonymized ULB rows with fictional merchant/customer metadata."""

import json
from functools import lru_cache
from pathlib import Path
from random import Random

from backend.app.schemas.input import Event

MERCHANTS = [
    "Northline Market",
    "Orbit Travel",
    "Evergreen Café",
    "Pixel Works",
    "Atlas Transit",
    "Summit Outfitters",
    "Nova Electronics",
    "Bloom & Co",
    "Maple Pharmacy",
    "Vista Hotels",
    "Harbor Books",
    "Lumen Fitness",
]
rng = Random()


@lru_cache
def pool():
    return json.loads(Path("data/samples/replay.json").read_text())


def sample(group="Mixed", r=rng):
    data = pool()
    if group == "Mixed":
        group = r.choices(
            list(data), [{"High": 5, "Medium": 13, "Low": 82}[g] for g in data]
        )[0]
    if group not in data:
        raise ValueError("No replay rows in this band")
    row = r.choice(data[group])
    return Event(
        customer_id=f"CUS-{r.randint(1001, 1299)}",
        merchant=r.choice(MERCHANTS),
        **{k: v for k, v in row.items() if k != "label"},
    ), bool(row["label"])
