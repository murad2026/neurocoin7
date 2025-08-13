import os
import sqlite3
from typing import Dict, Any


PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
DB_DIR = os.path.join(PROJECT_ROOT, "data")
DB_PATH = os.path.join(DB_DIR, "signals.db")


def _ensure_dir():
    os.makedirs(DB_DIR, exist_ok=True)


def get_conn() -> sqlite3.Connection:
    _ensure_dir()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS signals (
            id TEXT PRIMARY KEY,
            created_at INTEGER,
            type TEXT,
            symbol TEXT,
            interval TEXT,
            direction TEXT,
            entry_price REAL,
            entry_zone_low REAL,
            entry_zone_high REAL,
            stop_loss REAL,
            take_profit_1 REAL,
            take_profit_2 REAL,
            rr1 REAL,
            rr2 REAL,
            atr REAL,
            position_size REAL,
            risk_amount REAL,
            status TEXT
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS outcomes (
            signal_id TEXT,
            outcome TEXT,
            outcome_time INTEGER,
            r_achieved REAL,
            extra JSON,
            PRIMARY KEY (signal_id),
            FOREIGN KEY (signal_id) REFERENCES signals(id)
        )
        """
    )
    conn.commit()
    conn.close()


def save_trade_plan(plan: Dict[str, Any]) -> None:
    init_db()
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT OR REPLACE INTO signals (
            id, created_at, type, symbol, interval, direction,
            entry_price, entry_zone_low, entry_zone_high,
            stop_loss, take_profit_1, take_profit_2,
            rr1, rr2, atr, position_size, risk_amount, status
        ) VALUES (
            :id, strftime('%s','now'), :type, :symbol, :interval, :direction,
            :entry_price, :entry_zone_low, :entry_zone_high,
            :stop_loss, :take_profit_1, :take_profit_2,
            :rr1, :rr2, :atr, :position_size, :risk_amount, 'pending'
        )
        """,
        plan,
    )
    conn.commit()
    conn.close()


def save_signal(entry: Dict[str, Any]) -> None:
    # Сохраняем основное под ту же схему
    mapped = {
        "id": entry.get("id"),
        "type": entry.get("type", "signal"),
        "symbol": entry.get("symbol"),
        "interval": entry.get("interval"),
        "direction": entry.get("direction"),
        "entry_price": entry.get("entry_price"),
        "entry_zone_low": entry.get("entry_zone_low"),
        "entry_zone_high": entry.get("entry_zone_high"),
        "stop_loss": entry.get("stop_loss"),
        "take_profit_1": entry.get("take_profit_1"),
        "take_profit_2": entry.get("take_profit_2"),
        "rr1": entry.get("rr1"),
        "rr2": entry.get("rr2"),
        "atr": entry.get("atr"),
        "position_size": entry.get("position_size"),
        "risk_amount": entry.get("risk_amount"),
    }
    save_trade_plan(mapped)


