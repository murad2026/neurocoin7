import requests
import os
import time
from app.history_manager import load_history, save_history, update_status, get_all
from dotenv import load_dotenv

load_dotenv()

proxies = {
    'http': os.getenv('HTTP_PROXY'),
    'https': os.getenv('HTTPS_PROXY')
}

def get_binance_price(symbol):
    """Получает текущую цену монеты с Binance."""
    url = f"https://api.binance.com/api/v3/ticker/price?symbol={symbol}"
    try:
        proxies_arg = proxies if (proxies and (proxies.get('http') or proxies.get('https'))) else None
        response = requests.get(url, proxies=proxies_arg, timeout=10)
        response.raise_for_status()
        data = response.json()
        return float(data['price'])
    except Exception as e:
        print(f"[final_accuracy] Binance price error for {symbol}: {e}")
        return None

def calculate_accuracy(predicted, real):
    """Простая формула для accuracy (можно расширить)."""
    try:
        if real == 0:  # на случай форка/ошибки API
            return 0.0
        diff = abs(predicted - real)
        percent_error = (diff / real) * 100
        accuracy = max(0.0, 100.0 - percent_error)
        return round(accuracy, 2)
    except Exception as e:
        print(f"[final_accuracy] Ошибка в расчёте accuracy: {e}")
        return 0.0

def evaluate_predictions():
    """Проверяет все pending-прогнозы, у которых закончился window, и обновляет статус."""
    history = load_history()
    now = int(time.time())
    changed = False

    for entry in history:
        if entry.get("status") == "pending":
            # Проверяем завершён ли entry_window (timestamp_start + entry_window_minutes)
            entry_start = int(entry["timestamp_start"])
            window_sec = int(entry.get("entry_window_minutes", 60)) * 60
            end_time = entry_start + window_sec
            if now >= end_time:
                # Получаем реальную цену на момент закрытия окна (или ближе к текущему)
                symbol = entry["symbol"]
                real_price = get_binance_price(symbol)
                if real_price is None:
                    print(f"[final_accuracy] Пропуск {symbol}: не удалось получить цену")
                    continue
                predicted_price = float(entry["predicted_price"])
                accuracy = calculate_accuracy(predicted_price, real_price)
                # Обновляем статус и сохраняем дополнительные поля
                update_status(
                    prediction_id=entry["id"],
                    status="evaluated",
                    extra_fields={
                        "timestamp_end": end_time,
                        "real_price": real_price,
                        "final_accuracy": accuracy
                    }
                )
                changed = True
                print(f"[final_accuracy] Прогноз {entry['id']} ({symbol}): accuracy={accuracy}, real={real_price}")
    if changed:
        print("[final_accuracy] История обновлена.")
    else:
        print("[final_accuracy] Нет новых завершённых прогнозов.")

if __name__ == "__main__":
    evaluate_predictions()
