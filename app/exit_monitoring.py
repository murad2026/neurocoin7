import os
import time
import json
import requests
from datetime import datetime
from dotenv import load_dotenv
from symbol_utils import normalize_symbol_for_trading
from telegram_bot import send_telegram_message

load_dotenv()

PROXIES = {
    "http": os.getenv("HTTP_PROXY"),
    "https": os.getenv("HTTPS_PROXY")
}

PREDICTION_HISTORY_FILE = "predictions_history.json"
MONITORING_INTERVAL = 60  # в секундах
TAKE_PROFIT_PERCENT = 2.0
STOP_LOSS_PERCENT = -1.0


def load_history():
    if not os.path.exists(PREDICTION_HISTORY_FILE):
        return []
    with open(PREDICTION_HISTORY_FILE, "r") as f:
        return json.load(f)


def fetch_price(symbol):
    url = f"https://api.binance.com/api/v3/ticker/price?symbol={symbol}"
    response = requests.get(url, proxies=PROXIES, timeout=10)
    response.raise_for_status()
    return float(response.json()["price"])


def monitor_trade(entry):
    symbol = normalize_symbol_for_trading(entry["symbol"])
    predicted_price = entry["predicted_price"]
    direction = "long" if predicted_price < fetch_price(symbol) else "short"

    while True:
        try:
            current_price = fetch_price(symbol)
            delta = ((current_price - predicted_price) / predicted_price) * 100
            if direction == "short":
                delta *= -1

            if delta >= TAKE_PROFIT_PERCENT:
                msg = f"\u2705 *Выход из сделки — цель достигнута!*\n\nID: `{entry['id']}`\nМонета: `{symbol}`\nЦена выхода: {current_price:.2f}\nПрибыль: {delta:.2f}%"
                send_telegram_message(msg, TELEGRAM_CHAT_ID, TELEGRAM_CHAT_ID)
                break
            elif delta <= STOP_LOSS_PERCENT:
                msg = f"\u26a0\ufe0f *Выход из сделки — стоп-лосс!*\n\nID: `{entry['id']}`\nМонета: `{symbol}`\nЦена выхода: {current_price:.2f}\nУбыток: {delta:.2f}%"
                send_telegram_message(msg, TELEGRAM_CHAT_ID, TELEGRAM_CHAT_ID)
                break

            print(f"[INFO] Monitoring {symbol} | Price: {current_price} | Δ: {delta:.2f}%")
            time.sleep(MONITORING_INTERVAL)

        except Exception as e:
            print(f"[ERROR] {e}")
            time.sleep(MONITORING_INTERVAL)


if __name__ == "__main__":
    trade_id = input("Введите ID сделки для мониторинга: ").strip()
    history = load_history()
    entry = next((item for item in history if item["id"] == trade_id), None)
    if entry:
        monitor_trade(entry)
    else:
        print("\u274c Сделка не найдена по ID.")
