import json
import os
import time
import requests
from datetime import datetime

from symbol_utils import normalize_symbol_for_trading

HISTORY_FILE = 'prediction_history.json'
BINANCE_URL = 'https://api.binance.com/api/v3/klines'

# Прокси (если нужны)
proxies = {
    'http': os.getenv('PROXY_HTTP'),
    'https': os.getenv('PROXY_HTTPS')
}

def get_price_at_timestamp(symbol, target_timestamp):
    """Получить ближайшую закрывающую цену к timestamp (округляется до 1h свечи)"""
    symbol = normalize_symbol_for_trading(symbol)
    rounded_ts = target_timestamp - (target_timestamp % 3600)
    params = {
        'symbol': symbol,
        'interval': '1h',
        'startTime': rounded_ts * 1000,
        'endTime': (rounded_ts + 3600) * 1000,
        'limit': 1
    }
    response = requests.get(BINANCE_URL, params=params, proxies=proxies)
    response.raise_for_status()
    data = response.json()
    if data:
        return float(data[0][4])  # close price
    return None

def evaluate_pending_predictions():
    if not os.path.exists(HISTORY_FILE):
        return

    with open(HISTORY_FILE, 'r') as f:
        history = json.load(f)

    now = int(time.time())
    updated = False

    for entry in history:
        if entry.get('status') != 'pending':
            continue

        end_ts = entry['timestamp_start'] + entry['entry_window_minutes'] * 60
        if now < end_ts:
            continue  # пока ещё рано проверять

        try:
            actual_price = get_price_at_timestamp(entry['symbol'], end_ts)
            if actual_price is None:
                continue

            predicted = entry['predicted_price']
            error_percent = abs(predicted - actual_price) / actual_price * 100

            entry['status'] = 'evaluated'
            entry['actual_price'] = actual_price
            entry['error_percent'] = round(error_percent, 2)

            if error_percent <= 1:
                entry['accuracy_level'] = 'high'
            elif error_percent <= 3:
                entry['accuracy_level'] = 'medium'
            else:
                entry['accuracy_level'] = 'low'

            updated = True
        except Exception as e:
            print(f"Error evaluating prediction: {e}")

    if updated:
        with open(HISTORY_FILE, 'w') as f:
            json.dump(history, f, indent=2)
        print("✅ Предсказания обновлены и оценены.")
    else:
        print("ℹ️ Нет предсказаний для оценки.")

if __name__ == '__main__':
    evaluate_pending_predictions()
