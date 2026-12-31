import json
import logging
from datetime import timedelta

import numpy as np
from redis import RedisError
from sqlalchemy import select

from backend.app.models.tables import Alert, now
from backend.app.models.tables import Prediction as P
from backend.app.models.tables import Transaction as T
from backend.app.services.transactions import cache
from ml.explainability.engine import engine


def aggregate(rows):
    n = len(rows)
    fraud = sum(r.prediction for r in rows)
    return dict(
        total=n,
        detected=fraud,
        rate=fraud / max(n, 1),
        volume=round(sum(float(r.amount) for r in rows), 2),
        average=sum(r.probability for r in rows) / max(n, 1),
        risk={
            k: sum(r.risk_level == k for r in rows) for k in ("Low", "Medium", "High")
        },
    )


def summary(s, hours):
    key = None
    if cache:
        try:
            key = f"fg:summary:{hours}:{cache.get('fg:revision')}"
            if value := cache.get(key):
                return json.loads(value)
        except RedisError:
            logging.warning("Cache read unavailable")
    end = now()
    start = end - timedelta(hours=hours)
    result = s.execute(
        select(
            T.created_at,
            T.amount,
            T.label,
            T.customer_id,
            P.prediction,
            P.probability,
            P.risk_level,
        )
        .join(P)
        .where(T.created_at >= start - timedelta(hours=hours), T.created_at <= end)
        .order_by(T.created_at)
    ).all()
    buckets = [[] for _ in range(24 if hours <= 24 else 28)]
    previous = []
    rows = []
    customers = {}
    for r in result:
        dt = r.created_at.replace(tzinfo=end.tzinfo)
        if dt < start:
            previous.append(r)
            continue
        rows.append(r)
        buckets[
            min(len(buckets) - 1, int((dt - start) / (end - start) * len(buckets)))
        ].append(r)
        c = customers.setdefault(
            r.customer_id, dict(id=r.customer_id, count=0, volume=0, high=0)
        )
        c["count"] += 1
        c["volume"] += float(r.amount)
        c["high"] += int(r.risk_level == "High")
    metrics = aggregate(rows)
    series = [
        dict(
            time=(start + (end - start) * i / len(buckets)).isoformat(), **aggregate(b)
        )
        for i, b in enumerate(buckets)
    ]
    report = engine().report
    ref = np.array(report["amount_reference"])
    hist = np.histogram(
        [float(r.amount) for r in rows], [-np.inf, *report["amount_edges"], np.inf]
    )[0]
    cur = np.maximum(hist / max(len(rows), 1), 0.0001)
    psi = float(np.sum((cur - ref) * np.log(cur / ref))) if rows else None
    labeled = [r for r in rows if r.label is not None]
    tp = sum(r.prediction and r.label for r in labeled)
    predicted = sum(r.prediction for r in labeled)
    positives = sum(r.label for r in labeled)
    data = dict(
        **metrics,
        previous=aggregate(previous),
        series=series,
        customers=sorted(customers.values(), key=lambda c: -c["high"]),
        open_alerts=s.query(Alert).filter_by(status="Open").count(),
        monitor=dict(
            psi=psi,
            labels=len(labeled),
            precision=tp / predicted if predicted else None,
            recall=tp / positives if positives else None,
            distribution=np.histogram(
                [r.probability for r in rows], bins=10, range=(0, 1)
            )[0].tolist(),
        ),
    )
    if key:
        try:
            cache.setex(key, 5, json.dumps(data))
        except RedisError:
            logging.warning("Cache write unavailable")
    return data
