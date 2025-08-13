#!/usr/bin/env python3
"""
Скрипт для ручной генерации торговых планов по основным парам.
Полезно для тестирования и наполнения базы данных.
"""
import requests
import time
import sys

# Основные торговые пары
SYMBOLS = ["BTCUSDT", "ETHUSDT", "ADAUSDT", "SOLUSDT", "DOTUSDT"]
API_BASE = "http://127.0.0.1:10000"

def generate_plan(symbol, balance=2000, risk=1.5):
    """Генерирует торговый план для указанного символа"""
    url = f"{API_BASE}/trade_plan/{symbol}"
    params = {"balance": balance, "risk": risk}
    
    try:
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()
        
        if data["status"] == "success":
            plan = data["data"]
            print(f"✅ {symbol}: {plan['direction']} | RR: {plan['rr1']}/{plan['rr2']} | Risk: ${plan['risk_amount']}")
            return True
        else:
            print(f"❌ {symbol}: API error")
            return False
            
    except Exception as e:
        print(f"❌ {symbol}: {e}")
        return False

def main():
    if len(sys.argv) > 1:
        # Генерируем план для конкретного символа
        symbol = sys.argv[1].upper()
        balance = float(sys.argv[2]) if len(sys.argv) > 2 else 2000
        risk = float(sys.argv[3]) if len(sys.argv) > 3 else 1.5
        
        print(f"🎯 Generating plan for {symbol} (Balance: ${balance}, Risk: {risk}%)")
        generate_plan(symbol, balance, risk)
    else:
        # Генерируем планы для всех основных пар
        print(f"🚀 Generating trade plans for {len(SYMBOLS)} symbols...")
        
        success_count = 0
        for i, symbol in enumerate(SYMBOLS, 1):
            print(f"[{i}/{len(SYMBOLS)}] {symbol}...", end=" ")
            if generate_plan(symbol):
                success_count += 1
            time.sleep(1)  # Небольшая пауза между запросами
        
        print(f"\n📊 Generated {success_count}/{len(SYMBOLS)} trade plans successfully")

if __name__ == "__main__":
    main()
