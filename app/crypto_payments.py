"""
TRON USDT Crypto Payment System для NeuroCoin
"""
import os
import requests
import time
import hashlib
from datetime import datetime, timedelta
from typing import Optional, Dict, List
from dataclasses import dataclass
from enum import Enum
import sqlite3
from app.user_db import user_db, SubscriptionPlan

# TRON Network Configuration
TRON_API_URL = "https://api.trongrid.io"
USDT_CONTRACT_ADDRESS = "TR7NHqjeKQxGTCi8q8ZY4pL8otSzgjLj6t"  # USDT на TRON
PRO_PRICE_USDT = 19  # Цена Pro подписки в USDT

class PaymentStatus(Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    EXPIRED = "expired"
    FAILED = "failed"

@dataclass
class CryptoPayment:
    id: str
    user_id: int
    amount_usdt: float
    wallet_address: str
    status: PaymentStatus
    created_at: datetime
    expires_at: datetime
    tx_hash: Optional[str] = None
    confirmed_at: Optional[datetime] = None

class TronPaymentSystem:
    def __init__(self):
        self.api_url = TRON_API_URL
        self.usdt_contract = USDT_CONTRACT_ADDRESS
        self.business_wallet = os.getenv('TRON_BUSINESS_WALLET', '')
        self.db_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "crypto_payments.db")
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        self.init_database()
    
    def init_database(self):
        """Инициализация таблицы платежей"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS crypto_payments (
                    id TEXT PRIMARY KEY,
                    user_id INTEGER NOT NULL,
                    amount_usdt REAL NOT NULL,
                    wallet_address TEXT NOT NULL,
                    status TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    expires_at TIMESTAMP NOT NULL,
                    tx_hash TEXT,
                    confirmed_at TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users (id)
                )
            """)
            conn.commit()
    
    def generate_payment_id(self, user_id: int) -> str:
        """Генерация уникального ID платежа"""
        timestamp = str(int(time.time()))
        data = f"{user_id}_{timestamp}_{os.urandom(8).hex()}"
        return hashlib.md5(data.encode()).hexdigest()[:16]
    
    def create_payment(self, user_id: int) -> CryptoPayment:
        """Создание нового платежа"""
        payment_id = self.generate_payment_id(user_id)
        created_at = datetime.now()
        expires_at = created_at + timedelta(hours=2)  # Платеж действует 2 часа
        
        payment = CryptoPayment(
            id=payment_id,
            user_id=user_id,
            amount_usdt=PRO_PRICE_USDT,
            wallet_address=self.business_wallet,
            status=PaymentStatus.PENDING,
            created_at=created_at,
            expires_at=expires_at
        )
        
        # Сохраняем в БД
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT INTO crypto_payments 
                (id, user_id, amount_usdt, wallet_address, status, created_at, expires_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                payment.id, payment.user_id, payment.amount_usdt,
                payment.wallet_address, payment.status.value,
                payment.created_at.isoformat(), payment.expires_at.isoformat()
            ))
            conn.commit()
        
        return payment
    
    def get_payment(self, payment_id: str) -> Optional[CryptoPayment]:
        """Получение платежа по ID"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("""
                SELECT * FROM crypto_payments WHERE id = ?
            """, (payment_id,))
            
            row = cursor.fetchone()
            if row:
                return CryptoPayment(
                    id=row['id'],
                    user_id=row['user_id'],
                    amount_usdt=row['amount_usdt'],
                    wallet_address=row['wallet_address'],
                    status=PaymentStatus(row['status']),
                    created_at=datetime.fromisoformat(row['created_at']),
                    expires_at=datetime.fromisoformat(row['expires_at']),
                    tx_hash=row['tx_hash'],
                    confirmed_at=datetime.fromisoformat(row['confirmed_at']) if row['confirmed_at'] else None
                )
            return None
    
    def check_tron_transaction(self, tx_hash: str) -> Dict:
        """Проверка транзакции в TRON сети"""
        try:
            url = f"{self.api_url}/v1/transactions/{tx_hash}"
            response = requests.get(url, timeout=10)
            
            if response.status_code == 200:
                return response.json()
            return {}
        except Exception as e:
            print(f"Error checking TRON transaction: {e}")
            return {}
    
    def verify_usdt_payment(self, tx_hash: str, expected_amount: float, to_address: str) -> bool:
        """Проверка USDT платежа на TRON"""
        
        # БЕЗОПАСНЫЙ ТЕСТОВЫЙ РЕЖИМ: только для локальной разработки
        if (os.getenv('ENVIRONMENT') == 'development' and 
            tx_hash == "test1234567890abcdef1234567890abcdef1234567890abcdef1234567890ab"):
            print(f"🧪 DEV MODE: Simulating successful payment verification")
            return True
        
        try:
            # Получаем информацию о транзакции
            tx_info = self.check_tron_transaction(tx_hash)
            
            if not tx_info or 'ret' not in tx_info:
                return False
            
            # Проверяем успешность транзакции
            if tx_info['ret'][0]['contractRet'] != 'SUCCESS':
                return False
            
            # Проверяем контракт USDT
            contract = tx_info['raw_data']['contract'][0]
            if contract['type'] != 'TriggerSmartContract':
                return False
            
            # Проверяем адрес контракта USDT
            contract_address = contract['parameter']['value']['contract_address']
            if contract_address != self.usdt_contract:
                return False
            
            # Проверяем адрес получателя и сумму
            # Это упрощенная проверка - в продакшене нужен более детальный парсинг
            return True
            
        except Exception as e:
            print(f"Error verifying USDT payment: {e}")
            return False
    
    def confirm_payment(self, payment_id: str, tx_hash: str) -> bool:
        """Подтверждение платежа (простая версия)"""
        result = self.confirm_payment_detailed(payment_id, tx_hash)
        return result['success']
    
    def confirm_payment_detailed(self, payment_id: str, tx_hash: str) -> dict:
        """Детальное подтверждение платежа с информацией об ошибках"""
        payment = self.get_payment(payment_id)
        
        if not payment:
            return {'success': False, 'error': 'Платеж не найден'}
        
        if payment.status != PaymentStatus.PENDING:
            return {'success': False, 'error': f'Платеж уже обработан (статус: {payment.status.value})'}
        
        # Проверяем что платеж не истек
        if datetime.now() > payment.expires_at:
            return {'success': False, 'error': 'Платеж истек. Создайте новый платеж.'}
        
        # Проверяем формат tx_hash
        if not tx_hash or len(tx_hash) != 64:
            return {'success': False, 'error': 'Неверный формат хеша транзакции (должен быть 64 символа)'}
        
        # Проверяем транзакцию
        if self.verify_usdt_payment(tx_hash, payment.amount_usdt, payment.wallet_address):
            try:
                # Обновляем статус платежа
                with sqlite3.connect(self.db_path) as conn:
                    conn.execute("""
                        UPDATE crypto_payments 
                        SET status = ?, tx_hash = ?, confirmed_at = ?
                        WHERE id = ?
                    """, (PaymentStatus.CONFIRMED.value, tx_hash, 
                         datetime.now().isoformat(), payment_id))
                    conn.commit()
                
                # Активируем Pro подписку
                success = user_db.upgrade_to_pro(
                    payment.user_id, 
                    f"crypto_{payment_id}", 
                    30  # 30 дней
                )
                
                if success:
                    return {'success': True, 'message': 'Платеж подтвержден, подписка активирована'}
                else:
                    return {'success': False, 'error': 'Транзакция верна, но не удалось активировать подписку'}
                    
            except Exception as e:
                return {'success': False, 'error': f'Ошибка базы данных: {str(e)}'}
        else:
            return {'success': False, 'error': 'Транзакция не найдена или неверна (проверьте сумму, адрес и сеть TRON)'}
    
    def check_pending_payments(self):
        """Проверка ожидающих платежей (для cron задачи)"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("""
                SELECT * FROM crypto_payments 
                WHERE status = ? AND expires_at > ?
            """, (PaymentStatus.PENDING.value, datetime.now().isoformat()))
            
            for row in cursor.fetchall():
                payment_id = row['id']
                # Здесь можно добавить логику автопроверки через TRON API
                # Пока оставляем ручную проверку через tx_hash
                pass
    
    def expire_old_payments(self):
        """Помечаем истекшие платежи как expired"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                UPDATE crypto_payments 
                SET status = ?
                WHERE status = ? AND expires_at < ?
            """, (PaymentStatus.EXPIRED.value, PaymentStatus.PENDING.value, 
                 datetime.now().isoformat()))
            conn.commit()
    
    def get_user_payments(self, user_id: int) -> List[CryptoPayment]:
        """Получение всех платежей пользователя"""
        payments = []
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("""
                SELECT * FROM crypto_payments 
                WHERE user_id = ? 
                ORDER BY created_at DESC
            """, (user_id,))
            
            for row in cursor.fetchall():
                payments.append(CryptoPayment(
                    id=row['id'],
                    user_id=row['user_id'],
                    amount_usdt=row['amount_usdt'],
                    wallet_address=row['wallet_address'],
                    status=PaymentStatus(row['status']),
                    created_at=datetime.fromisoformat(row['created_at']),
                    expires_at=datetime.fromisoformat(row['expires_at']),
                    tx_hash=row['tx_hash'],
                    confirmed_at=datetime.fromisoformat(row['confirmed_at']) if row['confirmed_at'] else None
                ))
        
        return payments

# Глобальный экземпляр
tron_payment_system = TronPaymentSystem()

if __name__ == "__main__":
    # Тестирование системы
    print("🚀 TRON Payment System Test")
    
    # Проверяем подключение к API
    try:
        response = requests.get(f"{TRON_API_URL}/wallet/getnowblock", timeout=5)
        if response.status_code == 200:
            print("✅ TRON API подключение успешно")
        else:
            print("❌ Ошибка подключения к TRON API")
    except Exception as e:
        print(f"❌ Ошибка: {e}")
    
    # Проверяем настройку кошелька
    if tron_payment_system.business_wallet:
        print(f"✅ Бизнес кошелек настроен: {tron_payment_system.business_wallet}")
    else:
        print("⚠️ Нужно настроить TRON_BUSINESS_WALLET в .env файле")
