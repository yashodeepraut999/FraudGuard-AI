from datetime import datetime, timezone

from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
)
from sqlalchemy.orm import declarative_base

Base = declarative_base()


def now():
    return datetime.now(timezone.utc)


class Row:
    created_at = Column(
        DateTime(timezone=True), nullable=False, default=now, index=True
    )


class User(Row, Base):
    __tablename__ = "users"
    username = Column(String(80), primary_key=True)
    password_hash = Column(String(256), nullable=False)
    role = Column(String(16), nullable=False)


class Transaction(Row, Base):
    __tablename__ = "transactions"
    transaction_id = Column(String(64), primary_key=True)
    amount = Column(Numeric(15, 2), nullable=False)
    merchant = Column(String(80), nullable=False)
    customer_id = Column(String(50), nullable=False, index=True)
    source = Column(String(24), nullable=False)
    seconds = Column(Float, nullable=False)
    values = Column(JSON, nullable=False)
    label = Column(Boolean, nullable=True)


class Version(Row, Base):
    __tablename__ = "model_versions"
    version = Column(String(32), primary_key=True)
    name = Column(String(60), nullable=False)
    metrics = Column(JSON, nullable=False)


class Prediction(Row, Base):
    __tablename__ = "fraud_predictions"
    transaction_id = Column(ForeignKey("transactions.transaction_id"), primary_key=True)
    version = Column(ForeignKey("model_versions.version"), nullable=False)
    probability = Column(Float, nullable=False)
    risk_score = Column(Integer, nullable=False)
    risk_level = Column(String(8), nullable=False, index=True)
    prediction = Column(Boolean, nullable=False, index=True)
    explanation = Column(JSON, nullable=False)
    __table_args__ = (Index("risk_time", "risk_level", "created_at"),)


class Alert(Row, Base):
    __tablename__ = "fraud_alerts"
    transaction_id = Column(
        ForeignKey("fraud_predictions.transaction_id"), primary_key=True
    )
    status = Column(String(16), default="Open", nullable=False, index=True)


class Audit(Row, Base):
    __tablename__ = "audit_logs"
    id = Column(Integer, primary_key=True)
    actor = Column(String(80), nullable=False)
    action = Column(String(64), nullable=False)
    detail = Column(JSON, nullable=False)


class Settings(Row, Base):
    __tablename__ = "settings"
    id = Column(Integer, primary_key=True)
    low = Column(Integer, nullable=False)
    medium = Column(Integer, nullable=False)
