#!/usr/bin/env python3
"""
ДЕМО-система платежей для презентации
НЕ ИСПОЛЬЗУЕТСЯ В ПРОДАКШЕНЕ!
"""
import sys
import os

# Добавляем путь для импорта модулей
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.crypto_payments import TronPaymentSystem
from app.user_db import user_db

class DemoPaymentSystem(TronPaymentSystem):
    """Демо-версия платежной системы для презентации"""
    
    def verify_usdt_payment(self, tx_hash: str, expected_amount: float, to_address: str) -> bool:
        """ДЕМО: Всегда возвращает True для презентации"""
        print(f"🎭 DEMO MODE: Simulating payment verification")
        print(f"🎭 TX Hash: {tx_hash}")
        print(f"🎭 Amount: {expected_amount} USDT")
        print(f"🎭 Address: {to_address}")
        
        # В демо-режиме принимаем любой правильно отформатированный хеш
        if len(tx_hash) == 64:
            print(f"🎭 DEMO: Payment APPROVED (simulation only)")
            return True
        else:
            print(f"🎭 DEMO: Payment REJECTED (invalid format)")
            return False

def demo_payment_flow():
    """Демонстрация полного потока платежей"""
    print("🎭 ДЕМО-СИСТЕМА ПЛАТЕЖЕЙ")
    print("⚠️  ТОЛЬКО ДЛЯ ПРЕЗЕНТАЦИИ!")
    print("=" * 50)
    
    demo_system = DemoPaymentSystem()
    
    # Создаем демо-пользователя
    print("1️⃣ Создание демо-пользователя...")
    demo_user = user_db.create_user("demo@presentation.com", "demo123")
    if not demo_user:
        demo_user = user_db.authenticate_user("demo@presentation.com", "demo123")
    print(f"✅ Демо-пользователь: {demo_user.email}")
    
    # Создаем платеж
    print("\n2️⃣ Создание демо-платежа...")
    payment = demo_system.create_payment(demo_user.id)
    print(f"✅ Платеж: {payment.id}")
    
    # Демонстрируем ошибки
    print("\n3️⃣ Демо ошибок валидации...")
    
    # Короткий хеш
    result = demo_system.confirm_payment_detailed(payment.id, "123")
    print(f"Короткий хеш: {result}")
    
    # Успешный платеж
    print("\n4️⃣ Демо успешного платежа...")
    demo_hash = "demo1234567890abcdef1234567890abcdef1234567890abcdef1234567890ab"
    result = demo_system.confirm_payment_detailed(payment.id, demo_hash)
    print(f"Демо-платеж: {result}")
    
    print("\n" + "=" * 50)
    print("🎭 ДЕМО ЗАВЕРШЕНО!")
    print("⚠️  ЭТО БЫЛА ТОЛЬКО СИМУЛЯЦИЯ!")

if __name__ == "__main__":
    demo_payment_flow()
