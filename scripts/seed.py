"""Seed only a fresh demo database with a deliberately risk-enriched replay."""

import math
from datetime import timedelta
from random import Random

from backend.app.core.config import DEMO
from backend.app.database.session import Session, initialize
from backend.app.models.tables import Transaction, now
from backend.app.services.transactions import save
from streaming.simulator import sample


def seed():
    if not DEMO:
        raise RuntimeError("Only available in DEMO_MODE")
    initialize()
    r = Random(41)
    with Session() as s:
        if s.query(Transaction).first():
            print("Existing records preserved")
            return
        end = now()
        rows = []
        for h in range(168):
            n = round(
                (24 + 11 * math.cos((h - 5) * math.pi / 9) + r.randrange(-10, 14))
                * (3 if h < 24 else 0.42)
            )
            for _ in range(n):
                rows.append(
                    (end - timedelta(hours=h + r.random()), *sample("Mixed", r))
                )
        for i, group in enumerate(["Low", "High", "Medium", "Low", "Low"]):
            rows.append((end - timedelta(seconds=2 + i * 9), *sample(group, r)))
        dates, events, labels = zip(*rows)
        save(s, events, "Demo replay", "seed", dates, labels)
        print("Replayed", len(rows), "events")


if __name__ == "__main__":
    seed()
