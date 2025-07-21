import json
import os
from collections import defaultdict
import time

PREDICTION_HISTORY_FILE = 'predictions_history.json'
CONFIDENCE_WEIGHTS_FILE = 'confidence_weights.json'

# Диапазоны веса
MIN_WEIGHT = 0.5
MAX_WEIGHT = 1.5
INCREASE_THRESHOLD = 95.0
DECREASE_THRESHOLD = 90.0
STEP = 0.01

MODULES = ["model", "news", "social", "whales", "onchain", "events"]

def load_json(path):
    if not os.path.exists(path):
        return {} if path.endswith('.json') else []
    with open(path, 'r') as f:
        return json.load(f)

def save_json(path, data):
    with open(path, 'w') as f:
        json.dump(data, f, indent=2)

def update_confidence_weights():
    history = load_json(PREDICTION_HISTORY_FILE)
    weights = load_json(CONFIDENCE_WEIGHTS_FILE)

    updated_symbols = set()

    for entry in history:
        if entry.get("status") != "evaluated":
            continue

        symbol = entry.get("symbol")
        accuracy = entry.get("final_accuracy")
        modules = entry.get("modules_used")

        if not symbol or accuracy is None or not modules:
            continue

        if symbol not in weights:
            weights[symbol] = {mod: 1.0 for mod in MODULES}

        for mod in modules:
            if mod not in weights[symbol]:
                weights[symbol][mod] = 1.0

            current = weights[symbol][mod]
            if accuracy >= INCREASE_THRESHOLD:
                new_weight = min(current + STEP, MAX_WEIGHT)
            elif accuracy < DECREASE_THRESHOLD:
                new_weight = max(current - STEP, MIN_WEIGHT)
            else:
                new_weight = current

            weights[symbol][mod] = round(new_weight, 3)

        weights[symbol]["last_updated"] = int(time.time())
        updated_symbols.add(symbol)

    if updated_symbols:
        save_json(CONFIDENCE_WEIGHTS_FILE, weights)
        print(f"[UPDATED] Confidence weights updated for {len(updated_symbols)} symbols.")
    else:
        print("[INFO] No symbols were updated.")

if __name__ == "__main__":
    update_confidence_weights()
