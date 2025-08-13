import json
import os
from datetime import datetime

def default_serializer(obj):
    if isinstance(obj, datetime):
        return obj.isoformat()
    # Можно добавить поддержку других типов при необходимости
    return str(obj)

def enqueue_telegram_signal(prediction_entry):
    os.makedirs("telegram_queue", exist_ok=True)
    file_path = f"telegram_queue/{prediction_entry['id']}.json"
    try:
        json_str = json.dumps(prediction_entry, indent=2, default=default_serializer)
        with open(file_path, "w") as f:
            f.write(json_str)
        print(f"Saved signal {file_path} successfully.")
    except (TypeError, ValueError) as e:
        print(f"Error serializing prediction_entry: {e}")
        print("Offending data:", prediction_entry)

def enqueue_trade_plan(plan_entry):
    os.makedirs("telegram_queue", exist_ok=True)
    file_path = f"telegram_queue/{plan_entry['id']}.json"
    try:
        json_str = json.dumps(plan_entry, indent=2, default=default_serializer)
        with open(file_path, "w") as f:
            f.write(json_str)
        print(f"Saved trade plan {file_path} successfully.")
    except (TypeError, ValueError) as e:
        print(f"Error serializing trade_plan entry: {e}")
        print("Offending data:", plan_entry)

def enqueue_message(message_entry):
    """Универсальная функция для отправки любых сообщений в очередь"""
    os.makedirs("telegram_queue", exist_ok=True)
    timestamp = message_entry.get('timestamp', int(datetime.now().timestamp()))
    file_path = f"telegram_queue/msg_{timestamp}.json"
    try:
        json_str = json.dumps(message_entry, indent=2, default=default_serializer)
        with open(file_path, "w") as f:
            f.write(json_str)
        print(f"Saved message {file_path} successfully.")
    except (TypeError, ValueError) as e:
        print(f"Error serializing message entry: {e}")
        print("Offending data:", message_entry)
