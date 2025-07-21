import json
import os
from typing import List, Dict, Optional

HISTORY_PATH = "predictions_history.json"

def load_history(path: str = HISTORY_PATH) -> List[Dict]:
    """Загружает историю прогнозов из JSON-файла."""
    if not os.path.exists(path):
        return []
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, list):
            raise ValueError("History JSON is not a list")
        return data
    except Exception as e:
        print(f"[history_manager] Ошибка чтения истории: {e}")
        return []

def save_history(history: List[Dict], path: str = HISTORY_PATH):
    """Сохраняет историю прогнозов в JSON-файл."""
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(history, f, indent=2, ensure_ascii=False)
    except Exception as e:
        print(f"[history_manager] Ошибка сохранения истории: {e}")

def add_prediction(entry: Dict, path: str = HISTORY_PATH):
    """Добавляет новый прогноз в историю."""
    history = load_history(path)
    history.append(entry)
    save_history(history, path)

def find_by_id(prediction_id: str, path: str = HISTORY_PATH) -> Optional[Dict]:
    """Ищет прогноз по уникальному ID."""
    history = load_history(path)
    for entry in history:
        if str(entry.get("id")) == str(prediction_id):
            return entry
    return None

def update_status(prediction_id: str, status: str, extra_fields: Dict = None, path: str = HISTORY_PATH) -> bool:
    """
    Обновляет статус прогноза по ID.
    Можно также добавить дополнительные поля (например, результат, точность).
    """
    history = load_history(path)
    found = False
    for entry in history:
        if str(entry.get("id")) == str(prediction_id):
            entry["status"] = status
            if extra_fields:
                entry.update(extra_fields)
            found = True
            break
    if found:
        save_history(history, path)
    return found

def get_all(status: Optional[str] = None, path: str = HISTORY_PATH) -> List[Dict]:
    """Получить все прогнозы (опционально — только с нужным статусом)."""
    history = load_history(path)
    if status:
        return [x for x in history if x.get("status") == status]
    return history

def mark_notified(prediction_id: str, path: str = HISTORY_PATH) -> bool:
    """Пометить прогноз как отправленный (notified)."""
    return update_status(prediction_id, "notified", path=path)

def mark_result_notified(prediction_id: str, path: str = HISTORY_PATH) -> bool:
    """Пометить прогноз как отправленный результат (result_notified)."""
    return update_status(prediction_id, "result_notified", path=path)

def clear_history(path: str = HISTORY_PATH):
    """Полная очистка истории (для тестов/сброса)."""
    save_history([], path)

# Тестовое использование:
if __name__ == "__main__":
    # Добавить тестовый прогноз
    add_prediction({
        "symbol": "BTCUSDT",
        "predicted_price": 100000,
        "timestamp_start": 1234567890,
        "status": "pending",
        "id": "1234567890"
    })

    print("Вся история:", load_history())
    print("Pending:", get_all("pending"))
    print("Ищем по id=1234567890:", find_by_id("1234567890"))
    update_status("1234567890", "evaluated", {"real_price": 101000, "final_accuracy": 99.99})
    print("Обновлённая запись:", find_by_id("1234567890"))
    clear_history()
    print("После очистки:", load_history())
