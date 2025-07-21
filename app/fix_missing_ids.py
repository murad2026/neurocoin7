import json

with open("predictions_history.json", "r") as f:
    history = json.load(f)

updated = False
for entry in history:
    if "id" not in entry and "timestamp_start" in entry:
        entry["id"] = str(entry["timestamp_start"])
        updated = True

if updated:
    with open("predictions_history.json", "w") as f:
        json.dump(history, f, indent=2)
    print("✅ Добавлены отсутствующие поля 'id'.")
else:
    print("✔️ Все записи уже содержат поле 'id'.")
