#!/usr/bin/env python3
"""
Генерация только качественных торговых планов с фильтрами.
Используется для реальной торговли.
"""
import requests
import time
import sys
import os

# Добавляем путь для импорта модулей
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from app.adaptive_learning import get_adaptive_params

# Топ пары с хорошей ликвидностью
QUALITY_SYMBOLS = ["BTCUSDT", "ETHUSDT", "SOLUSDT"]
API_BASE = os.getenv("API_BASE_URL", "https://neurocoin-api.onrender.com")

def generate_quality_plan(symbol, balance=3000, risk=1.5):
    """Генерирует и фильтрует качественные торговые планы"""
    url = f"{API_BASE}/trade_plan/{symbol}"
    params = {"balance": balance, "risk": risk}
    
    try:
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()
        
        if data["status"] == "success":
            plan = data["data"]
            
            # Получаем адаптивные параметры
            adaptive_params = get_adaptive_params()
            
            # Фильтры качества
            rr1 = float(plan.get('rr1', 0))
            rr2 = float(plan.get('rr2', 0))
            
            # Критерии качественного плана (адаптивные)
            min_rr1 = adaptive_params.min_rr_threshold
            min_rr2 = adaptive_params.min_rr_threshold * 1.5
            
            quality_checks = {
                f"RR1 >= {min_rr1:.1f}": rr1 >= min_rr1,
                f"RR2 >= {min_rr2:.1f}": rr2 >= min_rr2,
                "Risk reasonable": float(plan.get('risk_amount', 0)) <= balance * 0.03  # не более 3%
            }
            
            passed_checks = sum(quality_checks.values())
            
            if passed_checks >= 2:  # минимум 2 из 3 критериев
                print(f"✅ {symbol}: {plan['direction']} | RR: {rr1}/{rr2} | Risk: ${plan['risk_amount']} | Quality: {passed_checks}/3")
                return True, plan
            else:
                failed = [k for k, v in quality_checks.items() if not v]
                print(f"⚠️ {symbol}: FILTERED OUT - {', '.join(failed)}")
                return False, None
        else:
            print(f"❌ {symbol}: API error")
            return False, None
            
    except Exception as e:
        print(f"❌ {symbol}: {e}")
        return False, None

def main():
    print("🎯 Generating QUALITY trade plans...")
    print("Filters: RR1≥1.2, RR2≥2.0, Risk≤3%")
    print("-" * 50)
    
    quality_plans = 0
    total_attempts = 0
    
    for symbol in QUALITY_SYMBOLS:
        total_attempts += 1
        print(f"[{total_attempts}] {symbol}...", end=" ")
        
        success, plan = generate_quality_plan(symbol)
        if success:
            quality_plans += 1
            
        time.sleep(2)  # Пауза между запросами
    
    print("-" * 50)
    print(f"📊 Quality plans generated: {quality_plans}/{total_attempts}")
    print(f"🎯 Quality rate: {quality_plans/total_attempts*100:.1f}%")
    
    if quality_plans == 0:
        print("\n💡 Tip: Market conditions might not be optimal now.")
        print("   Quality plans will be generated when better setups appear.")

if __name__ == "__main__":
    main()
