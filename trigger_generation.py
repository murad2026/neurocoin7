#!/usr/bin/env python3
"""
Принудительный триггер генерации планов для Render
Запускает генерацию прямо сейчас, не дожидаясь cron
"""
import requests
import time
import sys
import os

# Добавляем путь для импорта модулей
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from app.adaptive_learning import get_adaptive_params

# Топ пары для быстрой генерации
SYMBOLS = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "ADAUSDT", "DOTUSDT"]
API_BASE = "https://neurocoin-api.onrender.com"

def trigger_generation():
    """Принудительно запускает генерацию планов"""
    print("🚀 ПРИНУДИТЕЛЬНАЯ ГЕНЕРАЦИЯ ПЛАНОВ")
    print("=" * 50)
    
    generated_count = 0
    
    for symbol in SYMBOLS:
        print(f"🔄 Генерируем {symbol}...", end=" ")
        
        try:
            # Делаем запрос к API для генерации
            url = f"{API_BASE}/trade_plan/{symbol}"
            params = {"balance": 3000, "risk": 1.5}
            
            response = requests.get(url, params=params, timeout=15)
            response.raise_for_status()
            
            data = response.json()
            if data.get("status") == "success":
                plan = data["data"]
                print(f"✅ {plan['direction']} | RR: {plan['rr1']}")
                generated_count += 1
            else:
                print(f"❌ Error: {data}")
                
        except Exception as e:
            print(f"❌ Exception: {e}")
        
        # Пауза между запросами
        time.sleep(2)
    
    print("=" * 50)
    print(f"🎯 Сгенерировано планов: {generated_count}/{len(SYMBOLS)}")
    print(f"📊 Успешность: {generated_count/len(SYMBOLS)*100:.1f}%")
    
    if generated_count > 0:
        print("✅ Генерация успешна! Новые планы должны появиться в дашборде.")
    else:
        print("❌ Генерация неуспешна. Проверьте API или условия рынка.")
    
    return generated_count

if __name__ == "__main__":
    trigger_generation()
