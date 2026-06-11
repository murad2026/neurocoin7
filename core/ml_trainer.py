"""
Online (incremental) learning for Keras LSTM models.

After each 1h candle closes:
  1. Check if any open signal for that symbol/interval can be evaluated.
  2. Record outcome in DB.
  3. If enough new outcomes accumulated → fine-tune the model on recent data.
"""
from __future__ import annotations

import logging
import os
import pickle
from datetime import datetime, timezone
from typing import Optional

import numpy as np
import pandas as pd

from core.config import SYMBOLS, RETRAIN_LOOKBACK, ONLINE_EPOCHS, MIN_SAMPLES_RETRAIN
from core.database import db_session, Outcome, Signal, ModelStats, RetrainLog

log = logging.getLogger(__name__)

MODELS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "models")
SEQ_LEN = 60  # LSTM input window


def _model_path(symbol: str) -> str:
    for suffix in [f"_1h_model.h5", f"_model.h5"]:
        p = os.path.join(MODELS_DIR, symbol + suffix)
        if os.path.exists(p):
            return p
    return os.path.join(MODELS_DIR, f"{symbol}_1h_model.h5")


def _scaler_path(symbol: str) -> str:
    for suffix in [f"_1h_scaler.pkl", f"_scaler.pkl"]:
        p = os.path.join(MODELS_DIR, symbol + suffix)
        if os.path.exists(p):
            return p
    return os.path.join(MODELS_DIR, f"{symbol}_1h_scaler.pkl")


def _load_model(symbol: str):
    try:
        import tensorflow as tf  # noqa: F401
        from tensorflow import keras
        path = _model_path(symbol)
        if os.path.exists(path):
            return keras.models.load_model(path, compile=False)
    except Exception as e:
        log.warning("Cannot load model for %s: %s", symbol, e)
    return None


def _load_scaler(symbol: str):
    path = _scaler_path(symbol)
    if os.path.exists(path):
        with open(path, "rb") as f:
            return pickle.load(f)
    return None


def _save_model(model, symbol: str):
    path = _model_path(symbol)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    model.save(path)


def _fetch_ohlcv(symbol: str, limit: int = RETRAIN_LOOKBACK) -> Optional[pd.DataFrame]:
    """Fetch recent OHLCV from Binance (reuses existing data_loader if available)."""
    try:
        import sys
        sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
        from app.data_loader import fetch_binance_klines
        df = fetch_binance_klines(symbol, "1h", limit=limit)
        return df
    except Exception as e:
        log.warning("data_loader failed for %s: %s", symbol, e)
    try:
        import requests
        url = "https://api.binance.com/api/v3/klines"
        r = requests.get(url, params={"symbol": symbol, "interval": "1h", "limit": limit}, timeout=15)
        data = r.json()
        df = pd.DataFrame(data, columns=[
            "open_time", "open", "high", "low", "close", "volume",
            "close_time", "quote_volume", "trades", "taker_buy_base",
            "taker_buy_quote", "ignore"
        ])
        for col in ["open", "high", "low", "close", "volume"]:
            df[col] = df[col].astype(float)
        df["open_time"] = pd.to_datetime(df["open_time"], unit="ms", utc=True)
        return df
    except Exception as e:
        log.error("Binance fetch failed for %s: %s", symbol, e)
        return None


def _build_sequences(df: pd.DataFrame, scaler, seq_len: int = SEQ_LEN):
    """Build X, y arrays for LSTM fine-tuning."""
    features = ["open", "high", "low", "close", "volume"]
    arr = df[features].values.astype(float)
    arr_scaled = scaler.transform(arr)

    X, y = [], []
    for i in range(seq_len, len(arr_scaled)):
        X.append(arr_scaled[i - seq_len:i])
        # target: 1 if next close > current close, else 0
        y.append(1.0 if arr[i, 3] > arr[i - 1, 3] else 0.0)

    return np.array(X), np.array(y)


def evaluate_open_signals(symbol: str) -> int:
    """
    Check open signals for symbol against latest price.
    Returns number of signals evaluated.
    """
    df = _fetch_ohlcv(symbol, limit=10)
    if df is None or df.empty:
        return 0

    latest_close = float(df["close"].iloc[-1])
    evaluated = 0

    with db_session() as session:
        open_signals = (
            session.query(Signal)
            .filter(Signal.symbol == symbol, Signal.status == "pending")
            .all()
        )
        for sig in open_signals:
            result, r_achieved = _determine_outcome(sig, latest_close)
            if result is None:
                continue

            direction_correct = (
                (sig.direction == "LONG" and latest_close > sig.entry_price) or
                (sig.direction == "SHORT" and latest_close < sig.entry_price)
            )

            outcome = Outcome(
                signal_id=sig.id,
                result=result,
                closed_at=datetime.now(timezone.utc),
                r_achieved=r_achieved,
                actual_close=latest_close,
                was_correct=direction_correct,
            )
            session.add(outcome)
            sig.status = "closed"
            evaluated += 1

    if evaluated > 0:
        _update_model_stats(symbol)

    return evaluated


def _determine_outcome(sig: Signal, price: float):
    """Return (result_str, r_achieved) or (None, None) if still pending."""
    if sig.direction == "LONG":
        if price >= sig.take_profit_1:
            r = sig.rr1 or 1.0
            return "TP1", r
        if price >= (sig.take_profit_2 or 0):
            return "TP2", sig.rr2 or 2.0
        if price <= sig.stop_loss:
            return "SL", -1.0
    elif sig.direction == "SHORT":
        if price <= sig.take_profit_1:
            return "TP1", sig.rr1 or 1.0
        if price <= (sig.take_profit_2 or sig.take_profit_1):
            return "TP2", sig.rr2 or 2.0
        if price >= sig.stop_loss:
            return "SL", -1.0
    return None, None


def _update_model_stats(symbol: str):
    with db_session() as session:
        outcomes = (
            session.query(Outcome)
            .join(Signal)
            .filter(Signal.symbol == symbol)
            .all()
        )
        total = len(outcomes)
        correct = sum(1 for o in outcomes if o.was_correct)
        tp1 = sum(1 for o in outcomes if o.result == "TP1")
        tp2 = sum(1 for o in outcomes if o.result == "TP2")
        sl = sum(1 for o in outcomes if o.result == "SL")
        expired = sum(1 for o in outcomes if o.result == "expired")
        r_vals = [o.r_achieved for o in outcomes if o.r_achieved is not None]
        avg_r = float(np.mean(r_vals)) if r_vals else 0.0
        win_rate = correct / total if total > 0 else 0.0

        existing = session.query(ModelStats).filter_by(symbol=symbol).order_by(ModelStats.evaluated_at.desc()).first()
        retrain_count = (existing.retrain_count if existing else 0)

        stats = ModelStats(
            symbol=symbol,
            evaluated_at=datetime.now(timezone.utc),
            total_predictions=total,
            correct_predictions=correct,
            tp1_count=tp1,
            tp2_count=tp2,
            sl_count=sl,
            expired_count=expired,
            avg_r=avg_r,
            win_rate=win_rate,
            retrain_count=retrain_count,
        )
        session.add(stats)


def maybe_retrain(symbol: str):
    """Fine-tune model if enough new outcomes since last retrain."""
    with db_session() as session:
        last_log = (
            session.query(RetrainLog)
            .filter_by(symbol=symbol, success=True)
            .order_by(RetrainLog.triggered_at.desc())
            .first()
        )
        since = last_log.triggered_at if last_log else datetime.min.replace(tzinfo=timezone.utc)

        new_outcomes = (
            session.query(Outcome)
            .join(Signal)
            .filter(Signal.symbol == symbol, Outcome.closed_at > since)
            .count()
        )

    if new_outcomes < MIN_SAMPLES_RETRAIN:
        log.info("%s: only %d new outcomes, skipping retrain (need %d)", symbol, new_outcomes, MIN_SAMPLES_RETRAIN)
        return

    log.info("%s: %d new outcomes → starting online retrain", symbol, new_outcomes)
    _do_retrain(symbol)


def _do_retrain(symbol: str):
    model = _load_model(symbol)
    scaler = _load_scaler(symbol)
    if model is None or scaler is None:
        log.warning("%s: model or scaler not found, skipping retrain", symbol)
        return

    df = _fetch_ohlcv(symbol, limit=RETRAIN_LOOKBACK)
    if df is None or len(df) < SEQ_LEN + 10:
        log.warning("%s: not enough data for retrain", symbol)
        return

    try:
        import tensorflow as tf
        X, y = _build_sequences(df, scaler)

        model.compile(optimizer=tf.keras.optimizers.Adam(1e-4), loss="binary_crossentropy")
        loss_before = float(model.evaluate(X, y, verbose=0))

        model.fit(X, y, epochs=ONLINE_EPOCHS, batch_size=32, verbose=0)
        loss_after = float(model.evaluate(X, y, verbose=0))

        _save_model(model, symbol)

        with db_session() as session:
            entry = RetrainLog(
                symbol=symbol,
                samples_used=len(X),
                loss_before=loss_before,
                loss_after=loss_after,
                epochs=ONLINE_EPOCHS,
                success=True,
            )
            session.add(entry)

            stats = session.query(ModelStats).filter_by(symbol=symbol).order_by(ModelStats.evaluated_at.desc()).first()
            if stats:
                stats.last_retrained_at = datetime.now(timezone.utc)
                stats.retrain_count = (stats.retrain_count or 0) + 1

        log.info("%s: retrain done. loss %.4f → %.4f", symbol, loss_before, loss_after)

    except Exception as e:
        log.exception("%s: retrain failed: %s", symbol, e)
        with db_session() as session:
            session.add(RetrainLog(symbol=symbol, success=False, error_message=str(e)))


def run_evaluation_cycle():
    """Called by APScheduler every hour after candle close."""
    total = 0
    for symbol in SYMBOLS:
        try:
            n = evaluate_open_signals(symbol)
            total += n
            if n:
                maybe_retrain(symbol)
        except Exception as e:
            log.exception("Evaluation failed for %s: %s", symbol, e)
    log.info("Evaluation cycle done. Closed %d signals.", total)
    return total
