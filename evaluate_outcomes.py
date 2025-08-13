#!/usr/bin/env python3
"""
Скрипт для оценки результатов торговых планов.
Запускается периодически для проверки завершенных планов.
"""
import sys
import os

# Добавляем корневую директорию в путь
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.outcomes import evaluate_pending

def main():
    print("🔍 Evaluating pending trade plans...")
    try:
        updated = evaluate_pending(default_window_minutes=240)  # 4 часа для реальной торговли
        if updated > 0:
            print(f"✅ Evaluated {updated} trade plans")
        else:
            print("📊 No plans ready for evaluation")
        return 0
    except Exception as e:
        print(f"❌ Error: {e}")
        return 1

if __name__ == "__main__":
    exit(main())
