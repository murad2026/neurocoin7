import os
import sqlite3
import pandas as pd
import streamlit as st
from datetime import datetime


# Унифицированный путь к БД для всех сервисов
PROJECT_ROOT = os.path.abspath(os.path.dirname(__file__))
DB_PATH = os.path.join(PROJECT_ROOT, 'data', 'signals.db')


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


@st.cache_data(ttl=60)
def load_data():
    if not os.path.exists(DB_PATH):
        return pd.DataFrame(), pd.DataFrame()
    conn = get_conn()
    sig = pd.read_sql_query("SELECT * FROM signals ORDER BY created_at DESC", conn)
    outc = pd.read_sql_query("SELECT * FROM outcomes", conn)
    conn.close()
    return sig, outc


def ts_to_str(ts: int) -> str:
    try:
        return datetime.utcfromtimestamp(int(ts)).strftime("%Y-%m-%d %H:%M")
    except Exception:
        return ""


def main():
    st.set_page_config(page_title="NeuroCoin Trade Plans", layout="wide")
    st.title("NeuroCoin – Trade‑Plan Performance")

    # Controls
    colr1, colr2 = st.columns([1,3])
    if colr1.button("Reload data"):
        load_data.clear()
        st.rerun()
    colr2.caption(f"DB: {DB_PATH}")

    sig, outc = load_data()
    if sig.empty:
        st.info("No data yet. Generate trade plans to populate the dashboard.")
        return

    # Join outcomes
    df = sig.merge(outc, left_on="id", right_on="signal_id", how="left")
    df["created"] = df["created_at"].apply(ts_to_str)

    # KPIs
    evaluated = (df["status"] == "evaluated").sum()
    total = len(df)
    tp = (df["outcome"] == "TP1").sum()
    sl = (df["outcome"] == "SL").sum()
    expired = (df["outcome"] == "expired").sum()
    win_rate = round(tp / evaluated * 100, 2) if evaluated else 0.0
    avg_r = round(df["r_achieved"].dropna().astype(float).mean(), 3) if "r_achieved" in df else 0.0

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Total", total)
    c2.metric("Evaluated", int(evaluated))
    c3.metric("Win Rate TP1", f"{win_rate}%")
    c4.metric("Avg R", avg_r)
    c5.metric("Expired", int(expired))

    # Filters
    colf1, colf2 = st.columns(2)
    symbols = sorted(df["symbol"].dropna().unique().tolist())
    sel_symbol = colf1.selectbox("Symbol", options=["All"] + symbols, index=0)
    statuses = sorted(df["status"].dropna().unique().tolist())
    sel_status = colf2.selectbox("Status", options=["All"] + statuses, index=0)

    view = df.copy()
    if sel_symbol != "All":
        view = view[view["symbol"] == sel_symbol]
    if sel_status != "All":
        view = view[view["status"] == sel_status]

    # Table
    show_cols = [
        "created","symbol","interval","direction","entry_price","stop_loss",
        "take_profit_1","rr1","atr","position_size","status","outcome","r_achieved"
    ]
    existing_cols = [c for c in show_cols if c in view.columns]
    st.subheader("Signals")
    st.dataframe(view[existing_cols], use_container_width=True, hide_index=True)

    # Chart (R over time)
    if "created_at" in view.columns and "r_achieved" in view.columns:
        chart_df = view.dropna(subset=["r_achieved"]).copy()
        if not chart_df.empty:
            chart_df["created_dt"] = pd.to_datetime(chart_df["created_at"], unit="s")
            chart_df = chart_df.sort_values("created_dt")
            st.subheader("R Achieved over time (evaluated)")
            st.line_chart(chart_df.set_index("created_dt")["r_achieved"])


if __name__ == "__main__":
    main()


