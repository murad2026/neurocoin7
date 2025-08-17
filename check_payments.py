#!/usr/bin/env python3
"""
Автоматическая проверка платежей TRON USDT
Запускается по cron каждые 10 минут
"""
import sys
import os

# Добавляем путь для импорта модулей
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.crypto_payments import tron_payment_system
from datetime import datetime

def check_payments():
    """Проверка и обработка платежей"""
    print(f"🔍 Checking payments at {datetime.now()}")
    
    try:
        # Помечаем истекшие платежи
        tron_payment_system.expire_old_payments()
        print("✅ Expired old payments")
        
        # Проверяем ожидающие платежи
        tron_payment_system.check_pending_payments()
        print("✅ Checked pending payments")
        
        print("🎉 Payment check completed successfully")
        
    except Exception as e:
        print(f"❌ Error checking payments: {e}")
        return False
    
    return True

if __name__ == "__main__":
    success = check_payments()
    sys.exit(0 if success else 1)
