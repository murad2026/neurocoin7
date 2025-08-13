import os
import time
from typing import List, Tuple
import requests
import pandas as pd

from app.db import get_conn, init_db


def fetch_klines_1m(symbol: str, start_ts: int, end_ts: int) -> pd.DataFrame:
    url = "https://api.binance.com/api/v3/klines"
    params = {
        "symbol": symbol,
        "interval": "1m",
        "startTime": start_ts * 1000,
        "endTime": end_ts * 1000,
        "limit": 1000,
    }
    resp = requests.get(url, params=params, timeout=10)
    resp.raise_for_status()
    data = resp.json()
    if not data:
        return pd.DataFrame(columns=["open_time","open","high","low","close","volume","close_time"])  # empty
    df = pd.DataFrame(data, columns=[
        "open_time","open","high","low","close","volume","close_time",
        "qa","trades","tb_base","tb_quote","ignore"
    ])
    df = df[["open_time","high","low","close","close_time"]].copy()
    df = df.astype({"high":"float","low":"float","close":"float","open_time":"int64","close_time":"int64"})
    return df


def first_hit_outcome(direction: str, sl: float, tp1: float, entry_price: float, klines_1m: pd.DataFrame) -> Tuple[str, int, float]:
    # Conservative: если в одной минуте могли сработать оба — считаем, что первым был SL
    for _, row in klines_1m.iterrows():
        high = row["high"]
        low = row["low"]
        ts = int(row["close_time"] // 1000)
        if direction == "Long":
            if low <= sl:
                r = (sl - entry_price) / (entry_price - sl)
                return ("SL", ts, r)
            if high >= tp1:
                r = (tp1 - entry_price) / (entry_price - sl) if entry_price != sl else 0.0
                return ("TP1", ts, r)
        else:  # Short
            if high >= sl:
                r = (entry_price - sl) / (sl - entry_price)
                return ("SL", ts, r)
            if low <= tp1:
                r = (entry_price - tp1) / (sl - entry_price) if entry_price != sl else 0.0
                return ("TP1", ts, r)
    # expired
    last_close = float(klines_1m["close"].iloc[-1]) if not klines_1m.empty else entry_price
    if direction == "Long":
        r = (last_close - entry_price) / (entry_price - sl) if entry_price != sl else 0.0
    else:
        r = (entry_price - last_close) / (sl - entry_price) if sl != entry_price else 0.0
    end_ts = int(klines_1m["close_time"].iloc[-1] // 1000) if not klines_1m.empty else int(time.time())
    return ("expired", end_ts, r)


def evaluate_pending(default_window_minutes: int = 240) -> int:  # 4 часа по умолчанию
    init_db()
    now = int(time.time())
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM signals WHERE status = 'pending'")
    rows = cur.fetchall()
    updated = 0
    for row in rows:
        created_at = int(row["created_at"]) if row["created_at"] is not None else 0
        end_ts = created_at + default_window_minutes * 60
        if now < end_ts:
            continue  # окно ещё не завершено
        symbol = row["symbol"]
        direction = row["direction"] or "Long"
        entry_price = float(row["entry_price"] or 0)
        sl = float(row["stop_loss"] or 0)
        tp1 = float(row["take_profit_1"] or 0)
        # Забираем 1m маршрут
        try:
            kl = fetch_klines_1m(symbol, created_at, end_ts)
        except Exception:
            kl = pd.DataFrame()
        outcome, out_ts, r = first_hit_outcome(direction, sl, tp1, entry_price, kl)
        # Запись в outcomes и апдейт статуса
        cur.execute(
            "INSERT OR REPLACE INTO outcomes (signal_id, outcome, outcome_time, r_achieved, extra) VALUES (?,?,?,?,NULL)",
            (row["id"], outcome, out_ts, round(r, 4))
        )
        cur.execute("UPDATE signals SET status='evaluated' WHERE id=?", (row["id"],))
        updated += 1
    conn.commit()
    conn.close()
    return updated


if __name__ == "__main__":
    n = evaluate_pending()
    print(f"evaluated: {n}")



