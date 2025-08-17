#!/usr/bin/env python3
"""
Мокированное тестирование платежной системы
Симулирует успешные платежи без реальных денег
"""
import sys
import os

# Добавляем путь для импорта модулей
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.crypto_payments import tron_payment_system
from app.user_db import user_db

def mock_verify_usdt_payment(self, tx_hash, expected_amount, to_address):
    """Мокированная функция для тестирования"""
    print(f"🎭 MOCK: Проверяем транзакцию {tx_hash[:16]}...")
    print(f"🎭 MOCK: Ожидаемая сумма: {expected_amount} USDT")
    print(f"🎭 MOCK: Адрес получателя: {to_address}")
    
    # Симулируем успешную проверку для тестового хеша
    test_hash = "test1234567890abcdef1234567890abcdef1234567890abcdef1234567890ab"
    if tx_hash == test_hash:
        print("🎭 MOCK: ✅ Транзакция ВАЛИДНА (симуляция)")
        return True
    else:
        print("🎭 MOCK: ❌ Транзакция НЕ НАЙДЕНА (симуляция)")
        return False

def test_with_mock():
    """Тестирование с мокированной проверкой"""
    print("🎭 ТЕСТИРОВАНИЕ С МОКИРОВАНИЕМ")
    print("=" * 50)
    
    # Временно заменяем функцию проверки
    original_verify = tron_payment_system.verify_usdt_payment
    tron_payment_system.verify_usdt_payment = mock_verify_usdt_payment.__get__(tron_payment_system, type(tron_payment_system))
    
    try:
        # Создаем тестового пользователя
        print("1️⃣ Создание тестового пользователя...")
        test_user = user_db.create_user("mocktest@example.com", "password123")
        if not test_user:
            test_user = user_db.authenticate_user("mocktest@example.com", "password123")
        print(f"✅ Пользователь: ID {test_user.id}")
        
        # Создаем платеж
        print("\n2️⃣ Создание платежа...")
        payment = tron_payment_system.create_payment(test_user.id)
        print(f"✅ Платеж создан: {payment.id}")
        
        # Тест с неправильным хешем
        print("\n3️⃣ Тест с неправильным хешем...")
        wrong_hash = "wrong1234567890abcdef1234567890abcdef1234567890abcdef1234567890ab"
        result = tron_payment_system.confirm_payment_detailed(payment.id, wrong_hash)
        print(f"❌ Результат: {result}")
        
        # Тест с правильным хешем
        print("\n4️⃣ Тест с правильным хешем...")
        correct_hash = "test1234567890abcdef1234567890abcdef1234567890abcdef1234567890ab"
        result = tron_payment_system.confirm_payment_detailed(payment.id, correct_hash)
        print(f"✅ Результат: {result}")
        
        # Проверяем активацию подписки
        print("\n5️⃣ Проверка подписки...")
        subscription = user_db.get_user_subscription(test_user.id)
        if subscription:
            print(f"✅ Подписка активирована: {subscription.plan_type.value}")
            print(f"📅 Действует до: {subscription.expires_at}")
        else:
            print("❌ Подписка не активирована")
        
    finally:
        # Возвращаем оригинальную функцию
        tron_payment_system.verify_usdt_payment = original_verify
    
    print("\n" + "=" * 50)
    print("🎉 МОКИРОВАННОЕ ТЕСТИРОВАНИЕ ЗАВЕРШЕНО!")
    return True

if __name__ == "__main__":
    test_with_mock()
