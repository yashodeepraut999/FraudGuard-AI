import logging

from fastapi import HTTPException
from redis import Redis, RedisError
from sqlalchemy.exc import IntegrityError

from backend.app.core.config import REDIS
from backend.app.models.tables import (
    Alert,
    Audit,
    Prediction,
    Settings,
    Transaction,
    now,
)
from ml.explainability.engine import engine

cache = (
    Redis.from_url(REDIS, socket_connect_timeout=0.5, socket_timeout=0.5)
    if REDIS
    else None
)


def invalidate():
    if cache:
        try:
            cache.incr("fg:revision")
        except RedisError:
            logging.warning("Redis unavailable, summaries expire in 5s")


def serialize(t, p, a=None, details=False):
    dt = t.created_at.isoformat()
    item = dict(
        transaction_id=t.transaction_id,
        merchant=t.merchant,
        amount=float(t.amount),
        customer_id=t.customer_id,
        source=t.source,
        created_at=dt if "+" in dt else dt + "+00:00",
        probability=p.probability,
        risk_level=p.risk_level,
        risk_score=p.risk_score,
        prediction=p.prediction,
        version=p.version,
        status=a.status if a else "Clear",
    )
    if details:
        item.update(explanation=p.explanation, label=t.label, seconds=t.seconds)
    return item


def save(s, events, source, actor, dates=None, labels=None):
    predictions = engine().score(events, s.get(Settings, 1))
    txs = []
    preds = []
    alerts = []
    for i, (e, result) in enumerate(zip(events, predictions)):
        dt = dates[i] if dates else now()
        txs.append(
            Transaction(
                **e.model_dump(),
                source=source,
                created_at=dt,
                label=labels[i] if labels else None,
            )
        )
        preds.append(
            Prediction(transaction_id=e.transaction_id, created_at=dt, **result)
        )
        alerts.append(
            Alert(transaction_id=e.transaction_id, created_at=dt, status="Open")
            if result["prediction"] or result["risk_level"] == "High"
            else None
        )
    try:
        s.add_all(txs)
        s.flush()
        s.add_all(preds)
        s.flush()
        s.add_all([a for a in alerts if a])
        s.add(
            Audit(
                actor=actor,
                action="ingest",
                detail=dict(source=source, ids=[e.transaction_id for e in events]),
            )
        )
        s.commit()
    except IntegrityError:
        s.rollback()
        if any(s.get(Transaction, e.transaction_id) for e in events):
            raise HTTPException(409, "Transaction ID already recorded")
        raise
    invalidate()
    return [serialize(*row, details=True) for row in zip(txs, preds, alerts)]
