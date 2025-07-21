import os
import json
import time
import pytz
import requests
from datetime import datetime
from threading import Timer
from dotenv import load_dotenv

# Загрузка .env и очистка переменных прокси из окружения
os.environ.pop('HTTP_PROXY', None)
os.environ.pop('http_proxy', None)
os.environ.pop('HTTPS_PROXY', None)
os.environ.pop('https_proxy', None)

load_dotenv()

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN") or os.getenv("TELEGRAM_BOT_TOKEN")
API_URL = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
LOCAL_TIMEZONE = os.getenv("LOCAL_TIMEZONE", "Europe/Moscow")
USERS_FILE = "users.json"
FREE_LIMIT = 2  # Бесплатных сигналов в сутки

# Создаем сессию requests для Telegram без прокси
session = requests.Session()
session.trust_env = False  # Отключаем использование системных прокси в requests

# --- USERS LOGIC ---

def load_users():
    if os.path.exists(USERS_FILE):
        with open(USERS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

def save_users(users):
    with open(USERS_FILE, "w", encoding="utf-8") as f:
        json.dump(users, f, ensure_ascii=False, indent=2)

users = load_users()

def get_user(chat_id):
    chat_id = str(chat_id)
    if chat_id not in users:
        users[chat_id] = {
            "status": "free",
            "signals_today": 0,
            "last_signal_date": ""
        }
        save_users(users)
    return users[chat_id]

def reset_daily_limits():
    today = datetime.now().strftime("%Y-%m-%d")
    changed = False
    for user in users.values():
        if user.get("last_signal_date") != today:
            user["signals_today"] = 0
            user["last_signal_date"] = today
            changed = True
    if changed:
        save_users(users)

# --- TELEGRAM UTILS ---

def to_local_time(unix_timestamp):
    dt = datetime.utcfromtimestamp(unix_timestamp).replace(tzinfo=pytz.utc)
    local_dt = dt.astimezone(pytz.timezone(LOCAL_TIMEZONE))
    return local_dt.strftime('%Y-%m-%d %H:%M:%S %Z')

def send_telegram_message(text, chat_id):
    print(f"[DEBUG] Отправка Telegram сообщения в chat_id={chat_id}")
    API_URL = f"https://api.telegram.org/bot{os.getenv('TELEGRAM_TOKEN')}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": text.strip(),
        "parse_mode": "Markdown"
    }
    try:
        response = requests.post(API_URL, json=payload, timeout=10, proxies=None)
        print(f"[DEBUG] Ответ Telegram API: {response.status_code} {response.text}")
        if response.status_code != 200:
            print(f"[ERROR] Ошибка Telegram API: {response.text}")
        else:
            print("[OK] Сообщение успешно отправлено")
    except Exception as e:
        print(f"[ERROR] Исключение при отправке Telegram сообщения: {e}")

# --- Проверка лимитов ---

def can_send_signal(chat_id):
    user = get_user(chat_id)
    reset_daily_limits()
    if user["status"] == "pro":
        return True, ""
    today = datetime.now().strftime("%Y-%m-%d")
    if user["last_signal_date"] != today:
        user["signals_today"] = 0
        user["last_signal_date"] = today
        save_users(users)
    if user["signals_today"] < FREE_LIMIT:
        return True, ""
    return False, "🚫 Лимит бесплатных сигналов исчерпан!\n\nОформите /upgrade для PRO-доступа."

# --- Сигнал на вход в сделку ---

def send_trade_signal(entry, chat_id):
    print(f"[DEBUG] send_trade_signal called for chat_id={chat_id}, prediction_id={entry.get('id')}")
    allowed, message = can_send_signal(chat_id)
    if not allowed:
        send_telegram_message(message, chat_id)
        return

    user = get_user(chat_id)
    trade_type = "*Long*" if entry.get('short_term_prediction', '').lower() == "bullish" else "*Short*"
    window_start = to_local_time(entry['timestamp_start'])
    window_end = to_local_time(entry['timestamp_start'] + entry['entry_window_minutes'] * 60)
    text = f"""
🚀 *Новый сигнал!*

*ID:* `{entry.get('id', 'n/a')}`
*Вид:* {trade_type}
*Монета:* `{entry['symbol']}`
*Вход:* {window_start} — {window_end}
*Прогноз цена:* {entry['predicted_price']:.2f}
*Сумма:* ${entry.get('investment', 1000):.2f}
"""
    send_telegram_message(text, chat_id)

    today = datetime.now().strftime("%Y-%m-%d")
    user["signals_today"] += 1
    user["last_signal_date"] = today
    save_users(users)

# --- Результат сделки, отправляется позже ---

def send_trade_result(entry, chat_id):
    if entry.get('status') != 'evaluated':
        return
    predicted = entry['predicted_price']
    real = entry['real_price']
    accuracy = entry.get('final_accuracy', 0)
    profit = ((real - predicted) / predicted) * entry.get('investment', 1000) if predicted != 0 else 0
    trade_type = "*Long*" if predicted < real else "*Short*"
    window_start = to_local_time(entry['timestamp_start'])
    window_end = to_local_time(entry.get('timestamp_end', entry['timestamp_start'] + entry['entry_window_minutes'] * 60))

    text = f"""
🔢 *Результат сделки*

*ID:* `{entry.get('id', 'n/a')}`
*Вид:* {trade_type}
*Монета:* `{entry['symbol']}`
*Вход:* {window_start} — {window_end}
*Прогноз:* {predicted:.2f}
*Реальная цена:* {real:.2f}
*Точность:* {accuracy:.2f}%
*Потенциальная прибыль:* ${profit:.2f}
"""
    send_telegram_message(text, chat_id)

# --- Отложенная отправка результата ---

def send_result_later(prediction, chat_id):
    try:
        symbol = prediction['symbol']
        url = f"https://api.binance.com/api/v3/ticker/price?symbol={symbol}"
        resp = requests.get(url)
        resp.raise_for_status()
        real_price = float(resp.json()['price'])

        predicted = prediction['predicted_price']
        accuracy = 100 - abs(predicted - real_price) / real_price * 100
        profit = ((real_price - predicted) / predicted) * prediction.get('investment', 1000)

        prediction['real_price'] = real_price
        prediction['final_accuracy'] = accuracy
        prediction['status'] = 'evaluated'

        send_trade_result(prediction, chat_id)

    except Exception as e:
        print(f"[ERROR] Ошибка при отправке результата прогноза: {e}")

def schedule_result_send(prediction, chat_id):
    delay_sec = prediction['entry_window_minutes'] * 60 + 10  # +10 секунд буфера
    Timer(delay_sec, send_result_later, args=(prediction, chat_id)).start()