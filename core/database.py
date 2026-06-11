"""SQLAlchemy models and DB initialization."""
from __future__ import annotations

import os
from datetime import datetime, timezone

from sqlalchemy import (
    Column, Integer, Float, String, Text, DateTime,
    Boolean, ForeignKey, create_engine, Index
)
from sqlalchemy.orm import DeclarativeBase, relationship, sessionmaker, Session
from contextlib import contextmanager

from core.config import DATABASE_URL


class Base(DeclarativeBase):
    pass


class Signal(Base):
    __tablename__ = "signals"

    id = Column(String(64), primary_key=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), index=True)
    symbol = Column(String(20), nullable=False, index=True)
    interval = Column(String(10), nullable=False)
    direction = Column(String(10))  # LONG / SHORT
    entry_price = Column(Float)
    entry_zone_low = Column(Float)
    entry_zone_high = Column(Float)
    stop_loss = Column(Float)
    take_profit_1 = Column(Float)
    take_profit_2 = Column(Float)
    rr1 = Column(Float)
    rr2 = Column(Float)
    atr = Column(Float)
    position_size = Column(Float)
    risk_amount = Column(Float)
    confidence = Column(Float)
    status = Column(String(20), default="pending")  # pending / closed
    ml_prediction = Column(Float)  # raw model output

    outcome = relationship("Outcome", back_populates="signal", uselist=False)

    __table_args__ = (
        Index("ix_signals_symbol_created", "symbol", "created_at"),
    )


class Outcome(Base):
    __tablename__ = "outcomes"

    id = Column(Integer, primary_key=True, autoincrement=True)
    signal_id = Column(String(64), ForeignKey("signals.id"), nullable=False, unique=True)
    result = Column(String(10))  # TP1 / TP2 / SL / expired
    closed_at = Column(DateTime)
    r_achieved = Column(Float)
    actual_close = Column(Float)   # actual candle close used for eval
    was_correct = Column(Boolean)  # did direction prediction come true

    signal = relationship("Signal", back_populates="outcome")


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255))
    telegram_id = Column(String(64), unique=True, index=True)
    is_active = Column(Boolean, default=True)
    is_admin = Column(Boolean, default=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    last_seen = Column(DateTime)

    subscription = relationship("Subscription", back_populates="user", uselist=False)


class Subscription(Base):
    __tablename__ = "subscriptions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, unique=True)
    plan = Column(String(20), default="FREE")  # FREE / TRIAL / PRO
    expires_at = Column(DateTime)
    payment_id = Column(String(255))
    payment_method = Column(String(20))  # stripe / tron
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    user = relationship("User", back_populates="subscription")

    @property
    def is_active(self) -> bool:
        if self.plan == "FREE":
            return True
        if self.expires_at is None:
            return False
        return datetime.now(timezone.utc) < self.expires_at.replace(tzinfo=timezone.utc)


class ModelStats(Base):
    """Accuracy stats per symbol, updated after each outcome."""
    __tablename__ = "model_stats"

    id = Column(Integer, primary_key=True, autoincrement=True)
    symbol = Column(String(20), nullable=False, index=True)
    evaluated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    total_predictions = Column(Integer, default=0)
    correct_predictions = Column(Integer, default=0)
    tp1_count = Column(Integer, default=0)
    tp2_count = Column(Integer, default=0)
    sl_count = Column(Integer, default=0)
    expired_count = Column(Integer, default=0)
    avg_r = Column(Float, default=0.0)
    win_rate = Column(Float, default=0.0)
    last_retrained_at = Column(DateTime)
    retrain_count = Column(Integer, default=0)

    __table_args__ = (
        Index("ix_model_stats_symbol_eval", "symbol", "evaluated_at"),
    )


class RetrainLog(Base):
    """Log of every incremental model retrain."""
    __tablename__ = "retrain_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    symbol = Column(String(20), nullable=False)
    triggered_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    samples_used = Column(Integer)
    loss_before = Column(Float)
    loss_after = Column(Float)
    epochs = Column(Integer)
    success = Column(Boolean, default=True)
    error_message = Column(Text)


# ── Engine & session ─────────────────────────────────────────────────────────

_engine = None
_SessionLocal = None


def get_engine():
    global _engine
    if _engine is None:
        kwargs = {}
        if DATABASE_URL.startswith("sqlite"):
            os.makedirs("data", exist_ok=True)
            kwargs["connect_args"] = {"check_same_thread": False}
        _engine = create_engine(DATABASE_URL, **kwargs)
    return _engine


def init_db():
    """Create all tables."""
    Base.metadata.create_all(get_engine())


def get_session_factory() -> sessionmaker:
    global _SessionLocal
    if _SessionLocal is None:
        _SessionLocal = sessionmaker(bind=get_engine(), autocommit=False, autoflush=False)
    return _SessionLocal


@contextmanager
def db_session() -> Session:
    factory = get_session_factory()
    session = factory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
