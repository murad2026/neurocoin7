from dotenv import load_dotenv
load_dotenv()

import time
from datetime import datetime
from binance.client import Client  # pip install python-binance
from app.history_manager import load_history, save_history

BINANCE_SYMBOL = "BTCUSDT"

def get_current_price():
    # Можно заменить на свой способ, если используешь requests
    from binance.client import Client
    client = Client()  # Не указываем ключи, если только публичные данные
    ticker = client.get_symbol_ticker(symbol=BINANCE_SYMBOL)
    return float(ticker['price'])

def update_price_history():
    history = load_history()
    now = int(time.time())
    updated = False
    for entry in history:
        if entry['status'] != "pending":
            continue
        ts_start = entry['timestamp_start']
        window = entry.get('entry_window_minutes', 60)
        ts_end = entry.get('timestamp_end', ts_start + window * 60)
        if ts_start <= now <= ts_end:
            # Время окна прогноза!
            price = get_current_price()
            # Добавляем цену в price_history (поминутно)
            if 'price_history' not in entry:
                entry['price_history'] = []
            entry['price_history'].append({
                "timestamp": now,
                "price": price
            })
            updated = True
        if now > ts_end and entry['status'] == "pending":
            # Окно завершено — вычисляем результаты
            price = get_current_price()
            entry['real_price'] = price
            entry['status'] = "evaluated"
            # Аналитика — вычислить удержание и финальную точность:
            predicted = entry['predicted_price']
            price_hist = entry.get('price_history', [])
            holding_times = {
                "90-100": 0,
                "70-90": 0,
                "0-70": 0
            }
            for p in price_hist:
                pr = p['price']
                accuracy = 100 - abs(pr - predicted) / predicted * 100
                if accuracy >= 90:
                    holding_times["90-100"] += 1
                elif accuracy >= 70:
                    holding_times["70-90"] += 1
                else:
                    holding_times["0-70"] += 1
            entry['holding_times'] = {
                "90-100": holding_times["90-100"],  # минут
                "70-90": holding_times["70-90"],
                "0-70": holding_times["0-70"]
            }
            entry['final_accuracy'] = max([100 - abs(p['price'] - predicted) / predicted * 100 for p in price_hist] or [0])
            updated = True
    if updated:
        save_history(history)

if __name__ == "__main__":
    while True:
        update_price_history()
        print(f"[{datetime.now()}] Updated price history")
        time.sleep(60)

