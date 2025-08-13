import os
import json
import time
from datetime import datetime, timedelta
from statistics import mean

from app.db import get_conn, init_db


def generate_daily_report(days: int = 1) -> str:
    init_db()
    now = int(time.time())
    since = now - days * 86400
    conn = get_conn()
    cur = conn.cursor()

    cur.execute("SELECT COUNT(1) FROM signals WHERE created_at >= ?", (since,))
    total = cur.fetchone()[0]

    cur.execute("SELECT COUNT(1) FROM signals WHERE status='pending' AND created_at >= ?", (since,))
    pending = cur.fetchone()[0]

    cur.execute("SELECT COUNT(1) FROM signals WHERE status='evaluated' AND created_at >= ?", (since,))
    evaluated = cur.fetchone()[0]

    cur.execute(
        """
        SELECT o.outcome, o.r_achieved
        FROM outcomes o
        JOIN signals s ON s.id = o.signal_id
        WHERE s.created_at >= ?
        """,
        (since,),
    )
    rows = cur.fetchall()
    conn.close()

    outcomes = [r[0] for r in rows]
    r_vals = [float(r[1]) for r in rows if r[1] is not None]

    tp = outcomes.count("TP1")
    sl = outcomes.count("SL")
    expired = outcomes.count("expired")
    win_rate = round(tp / evaluated * 100, 2) if evaluated else 0.0
    avg_r = round(mean(r_vals), 3) if r_vals else 0.0

    report = {
        "since": since,
        "until": now,
        "summary": {
            "total": total,
            "pending": pending,
            "evaluated": evaluated,
            "win_rate_tp1_percent": win_rate,
            "avg_r": avg_r,
            "outcomes": {"TP1": tp, "SL": sl, "expired": expired},
        },
    }

    reports_dir = os.path.join(os.getcwd(), "reports")
    os.makedirs(reports_dir, exist_ok=True)
    day_str = datetime.utcfromtimestamp(now).strftime("%Y-%m-%d")
    path = os.path.join(reports_dir, f"daily_{day_str}.json")
    with open(path, "w") as f:
        json.dump(report, f, indent=2)
    return path


if __name__ == "__main__":
    p = generate_daily_report(1)
    print(p)



