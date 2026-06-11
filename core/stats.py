"""Compute accuracy stats for public page and admin panel."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Dict, List

from sqlalchemy import func

from core.database import db_session, Signal, Outcome, ModelStats, User, Subscription


def get_public_stats() -> Dict:
    """Stats shown on the public accuracy page."""
    with db_session() as session:
        per_symbol = []
        for symbol in _get_symbols(session):
            rows = (
                session.query(Outcome, Signal)
                .join(Signal, Outcome.signal_id == Signal.id)
                .filter(Signal.symbol == symbol)
                .all()
            )
            if not rows:
                continue
            total = len(rows)
            wins = sum(1 for o, s in rows if o.result in ("TP1", "TP2"))
            r_vals = [o.r_achieved for o, s in rows if o.r_achieved is not None]
            last_stat = (
                session.query(ModelStats)
                .filter_by(symbol=symbol)
                .order_by(ModelStats.evaluated_at.desc())
                .first()
            )
            per_symbol.append({
                "symbol": symbol,
                "total": total,
                "wins": wins,
                "win_rate": round(wins / total * 100, 1) if total else 0,
                "avg_r": round(sum(r_vals) / len(r_vals), 3) if r_vals else 0,
                "last_retrained": last_stat.last_retrained_at.strftime("%Y-%m-%d %H:%M") if last_stat and last_stat.last_retrained_at else "—",
                "retrain_count": last_stat.retrain_count if last_stat else 0,
            })

        overall_total = sum(s["total"] for s in per_symbol)
        overall_wins = sum(s["wins"] for s in per_symbol)

        recent = _recent_signals(session, limit=10)
        return {
            "per_symbol": per_symbol,
            "overall_total": overall_total,
            "overall_win_rate": round(overall_wins / overall_total * 100, 1) if overall_total else 0,
            "recent_signals": recent,
        }


def get_admin_stats() -> Dict:
    """Stats for admin panel."""
    with db_session() as session:
        total_users = session.query(func.count(User.id)).scalar() or 0
        pro_users = (
            session.query(func.count(Subscription.id))
            .filter(Subscription.plan == "PRO")
            .scalar() or 0
        )
        trial_users = (
            session.query(func.count(Subscription.id))
            .filter(Subscription.plan == "TRIAL")
            .scalar() or 0
        )
        total_signals = session.query(func.count(Signal.id)).scalar() or 0
        closed_signals = session.query(func.count(Signal.id)).filter(Signal.status == "closed").scalar() or 0

        per_symbol = []
        for symbol in _get_symbols(session):
            last = (
                session.query(ModelStats)
                .filter_by(symbol=symbol)
                .order_by(ModelStats.evaluated_at.desc())
                .first()
            )
            if last:
                per_symbol.append({
                    "symbol": symbol,
                    "total": last.total_predictions,
                    "win_rate": round(last.win_rate * 100, 1),
                    "avg_r": round(last.avg_r, 3),
                    "retrain_count": last.retrain_count,
                    "last_retrained": last.last_retrained_at.strftime("%Y-%m-%d %H:%M") if last.last_retrained_at else "—",
                })

        signals = _recent_signals(session, limit=50)
        users = _recent_users(session, limit=50)

        return {
            "total_users": total_users,
            "pro_users": pro_users,
            "trial_users": trial_users,
            "total_signals": total_signals,
            "closed_signals": closed_signals,
            "model_stats": per_symbol,
            "signals": signals,
            "users": users,
        }


def _get_symbols(session) -> List[str]:
    rows = session.query(Signal.symbol).distinct().all()
    symbols = [r[0] for r in rows]
    if not symbols:
        from core.config import SYMBOLS
        symbols = SYMBOLS
    return symbols


def _recent_signals(session, limit: int = 10) -> List[Dict]:
    rows = (
        session.query(Signal, Outcome)
        .outerjoin(Outcome, Signal.id == Outcome.signal_id)
        .order_by(Signal.created_at.desc())
        .limit(limit)
        .all()
    )
    result = []
    for sig, out in rows:
        result.append({
            "id": sig.id[:8],
            "symbol": sig.symbol,
            "direction": sig.direction,
            "entry": sig.entry_price,
            "tp1": sig.take_profit_1,
            "sl": sig.stop_loss,
            "rr1": sig.rr1,
            "confidence": round(sig.confidence * 100, 1) if sig.confidence else None,
            "status": sig.status,
            "result": out.result if out else "—",
            "r_achieved": out.r_achieved if out else None,
            "created_at": sig.created_at.strftime("%Y-%m-%d %H:%M") if sig.created_at else "—",
        })
    return result


def _recent_users(session, limit: int = 50) -> List[Dict]:
    rows = (
        session.query(User, Subscription)
        .outerjoin(Subscription, User.id == Subscription.user_id)
        .order_by(User.created_at.desc())
        .limit(limit)
        .all()
    )
    result = []
    for user, sub in rows:
        result.append({
            "id": user.id,
            "email": user.email,
            "telegram_id": user.telegram_id,
            "plan": sub.plan if sub else "FREE",
            "active": sub.is_active if sub else True,
            "expires_at": sub.expires_at.strftime("%Y-%m-%d") if sub and sub.expires_at else "—",
            "created_at": user.created_at.strftime("%Y-%m-%d") if user.created_at else "—",
        })
    return result
