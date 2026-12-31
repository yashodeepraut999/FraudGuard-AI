import logging
from datetime import timedelta
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import or_, text
from sqlalchemy.orm import defer

from backend.app.core.auth import admin, current, issue, login
from backend.app.core.config import DEMO, KAFKA
from backend.app.database.session import session
from backend.app.models.tables import Alert, Audit, Settings, now
from backend.app.models.tables import Prediction as P
from backend.app.models.tables import Transaction as T
from backend.app.schemas.input import Event, Feedback, Login, Policy, Simulation
from backend.app.services.analytics import summary
from backend.app.services.transactions import invalidate, save, serialize
from ml.explainability.engine import engine
from streaming.producer import send
from streaming.simulator import pool, sample

public = APIRouter(prefix="/api/v1")
api = APIRouter(prefix="/api/v1", dependencies=[Depends(current)])


@public.get("/health")
def health(s=Depends(session)):
    s.execute(text("SELECT 1"))
    return dict(
        status="ok",
        version=engine().version,
        demo=DEMO,
        stream="Kafka" if KAFKA else "Direct",
    )


@public.post("/auth/login")
def sign_in(body: Login, s=Depends(session)):
    return login(body, s)


@public.post("/auth/demo")
def guest():
    if not DEMO:
        raise HTTPException(403, "Demo disabled")
    return issue("guest", "demo")


@api.post("/predict")
def predict(body: Event, s=Depends(session)):
    return dict(
        transaction_id=body.transaction_id,
        amount=body.amount,
        **engine().score([body], s.get(Settings, 1))[0],
    )


@api.post("/transactions", status_code=201)
def store(body: Event, s=Depends(session), user=Depends(current)):
    return save(s, [body], "Sandbox" if DEMO else "API", user["sub"])[0]


@api.get("/transactions")
@api.get("/fraud/alerts")
def transactions(
    request: Request,
    q: str = Query("", max_length=80),
    risk: Literal["Low", "Medium", "High"] | None = None,
    flagged: bool | None = None,
    hours: int = Query(0, ge=0, le=8760),
    limit: int = Query(25, ge=1, le=100),
    offset: int = Query(0, ge=0),
    s=Depends(session),
):
    query = (
        s.query(T, P, Alert)
        .join(P, T.transaction_id == P.transaction_id)
        .outerjoin(Alert, P.transaction_id == Alert.transaction_id)
    )
    if request.url.path.endswith("/alerts"):
        query = query.filter(Alert.transaction_id != None)
    if q:
        query = query.filter(
            or_(
                *[
                    col.icontains(q, autoescape=True)
                    for col in [T.transaction_id, T.customer_id, T.merchant]
                ]
            )
        )
    if risk:
        query = query.filter(P.risk_level == risk)
    if flagged is not None:
        query = query.filter(P.prediction == flagged)
    if hours:
        query = query.filter(T.created_at >= now() - timedelta(hours=hours))
    total = query.count()
    rows = (
        query.options(defer(P.explanation), defer(T.values))
        .order_by(T.created_at.desc(), T.transaction_id)
        .offset(offset)
        .limit(limit)
    )
    return dict(total=total, items=[serialize(*row) for row in rows])


@api.get("/transactions/{transaction_id}")
def details(transaction_id: str, s=Depends(session)):
    t = s.get(T, transaction_id)
    if not t:
        raise HTTPException(404, "Transaction not found")
    return serialize(t, s.get(P, transaction_id), s.get(Alert, transaction_id), True)


@api.put("/transactions/{transaction_id}/feedback")
def feedback(
    transaction_id: str, body: Feedback, user=Depends(admin), s=Depends(session)
):
    t = s.get(T, transaction_id)
    if not t:
        raise HTTPException(404, "Transaction not found")
    t.label = body.fraud
    alert = s.get(Alert, transaction_id)
    if alert:
        alert.status = "Reviewed"
    s.add(
        Audit(
            actor=user["sub"],
            action="feedback",
            detail=dict(id=transaction_id, fraud=body.fraud),
        )
    )
    s.commit()
    invalidate()
    return details(transaction_id, s)


@api.get("/analytics/summary")
def analytics(hours: int = Query(24, ge=1, le=168), s=Depends(session)):
    return summary(s, hours)


@api.get("/models/metrics")
def metrics():
    return engine().report


@api.get("/settings")
def settings(s=Depends(session)):
    obj = s.get(Settings, 1)
    return dict(low=obj.low, medium=obj.medium, groups=list(pool()) if DEMO else [])


@api.put("/settings")
def change(body: Policy, user=Depends(admin), s=Depends(session)):
    obj = s.get(Settings, 1)
    obj.low, obj.medium = body.low, body.medium
    s.add(Audit(actor=user["sub"], action="policy", detail=body.model_dump()))
    s.commit()
    return settings(s)


@api.get("/sample")
def replay(group: Literal["Low", "Medium", "High", "Mixed"] = "Mixed"):
    if not DEMO:
        raise HTTPException(403, "Replay disabled")
    return sample(group)[0]


@api.post("/simulate", status_code=202)
def simulate(body: Simulation, s=Depends(session)):
    if not DEMO:
        raise HTTPException(403, "Replay disabled")
    pairs = [sample(body.group) for _ in range(body.count)]
    if KAFKA:
        try:
            send(pairs)
        except Exception:
            logging.exception("Kafka delivery error")
            raise HTTPException(
                503, "Broker unavailable. Check transaction history before retrying."
            )
    else:
        save(
            s,
            [e for e, _ in pairs],
            "Direct replay",
            "simulator",
            labels=[y for _, y in pairs],
        )
    return dict(
        ids=[e.transaction_id for e, _ in pairs], mode="Kafka" if KAFKA else "Direct"
    )
