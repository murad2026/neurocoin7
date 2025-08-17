#!/usr/bin/env python3
"""
Комплексное тестирование системы платежей
"""
import sys
import os

# Добавляем путь для импорта модулей
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.crypto_payments import tron_payment_system
from app.user_db import user_db

def test_payment_system():
    """Полное тестирование системы платежей"""
    print("🧪 КОМПЛЕКСНОЕ ТЕСТИРОВАНИЕ ПЛАТЕЖЕЙ")
    print("=" * 50)
    
    # Создаем тестового пользователя
    print("1️⃣ Создание тестового пользователя...")
    try:
        test_user = user_db.create_user("test@payment.test", "password123")
        if test_user:
            print(f"✅ Пользователь создан: ID {test_user.id}")
            user_id = test_user.id
        else:
            # Пользователь уже существует
            test_user = user_db.authenticate_user("test@payment.test", "password123")
            user_id = test_user.id
            print(f"✅ Пользователь найден: ID {user_id}")
    except Exception as e:
        print(f"❌ Ошибка пользователя: {e}")
        return False
    
    # Создаем платеж
    print("\n2️⃣ Создание платежа...")
    try:
        payment = tron_payment_system.create_payment(user_id)
        print(f"✅ Платеж создан: {payment.id}")
        print(f"💰 Сумма: {payment.amount_usdt} USDT")
        print(f"📍 Адрес: {payment.wallet_address or 'НЕ УСТАНОВЛЕН!'}")
        print(f"⏰ Истекает: {payment.expires_at}")
    except Exception as e:
        print(f"❌ Ошибка создания платежа: {e}")
        return False
    
    # Тесты валидации
    print("\n3️⃣ Тестирование валидации...")
    
    # Тест 1: Пустой хеш
    result = tron_payment_system.confirm_payment_detailed(payment.id, "")
    print(f"Пустой хеш: {'✅' if not result['success'] else '❌'} {result['error']}")
    
    # Тест 2: Короткий хеш
    result = tron_payment_system.confirm_payment_detailed(payment.id, "123")
    print(f"Короткий хеш: {'✅' if not result['success'] else '❌'} {result['error']}")
    
    # Тест 3: Правильный формат, но несуществующий
    fake_hash = "1234567890abcdef" * 4
    result = tron_payment_system.confirm_payment_detailed(payment.id, fake_hash)
    print(f"Фейковый хеш: {'✅' if not result['success'] else '❌'} {result['error']}")
    
    # Тест 4: Несуществующий платеж
    result = tron_payment_system.confirm_payment_detailed("nonexistent", fake_hash)
    print(f"Несуществующий платеж: {'✅' if not result['success'] else '❌'} {result['error']}")
    
    # Проверка автоматических функций
    print("\n4️⃣ Тестирование автоматических функций...")
    try:
        tron_payment_system.expire_old_payments()
        print("✅ Истечение старых платежей работает")
        
        tron_payment_system.check_pending_payments()
        print("✅ Проверка ожидающих платежей работает")
    except Exception as e:
        print(f"❌ Ошибка автофункций: {e}")
    
    # Проверка переменных окружения
    print("\n5️⃣ Проверка конфигурации...")
    business_wallet = os.getenv('TRON_BUSINESS_WALLET')
    if business_wallet:
        print(f"✅ TRON_BUSINESS_WALLET: {business_wallet[:10]}...{business_wallet[-10:]}")
    else:
        print("❌ TRON_BUSINESS_WALLET не установлен!")
    
    print("\n" + "=" * 50)
    print("🎉 ТЕСТИРОВАНИЕ ЗАВЕРШЕНО!")
    print("\n📋 СЛЕДУЮЩИЕ ШАГИ:")
    print("1. Установите TRON_BUSINESS_WALLET в переменных окружения")
    print("2. Протестируйте веб-интерфейс: https://neurocoin-webapp.onrender.com/crypto-payment")
    print("3. Проверьте cron job на Render: neurocoin-payment-checker")
    
    return True

if __name__ == "__main__":
    success = test_payment_system()
    sys.exit(0 if success else 1)
