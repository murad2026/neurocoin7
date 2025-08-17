"""
Система управления пользователями и подписками для NeuroCoin
"""
import sqlite3
import hashlib
import secrets
import os
from datetime import datetime, timedelta
from typing import Optional, Dict, List
from dataclasses import dataclass
from enum import Enum

# Путь к БД пользователей
USER_DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "users.db")

class SubscriptionPlan(Enum):
    FREE = "free"
    TRIAL = "trial"
    PRO = "pro"

class SubscriptionStatus(Enum):
    ACTIVE = "active"
    EXPIRED = "expired"
    CANCELLED = "cancelled"

@dataclass
class User:
    id: int
    email: str
    password_hash: str
    telegram_id: Optional[int]
    telegram_username: Optional[str]
    created_at: datetime
    last_login: Optional[datetime]
    is_active: bool = True

@dataclass
class Subscription:
    id: int
    user_id: int
    plan_type: SubscriptionPlan
    status: SubscriptionStatus
    created_at: datetime
    expires_at: Optional[datetime]
    stripe_subscription_id: Optional[str] = None

@dataclass
class UserPlan:
    id: int
    user_id: int
    plan_id: str  # ID из signals.db
    symbol: str
    received_at: datetime
    viewed: bool = False

class UserDatabase:
    def __init__(self):
        self.db_path = USER_DB_PATH
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        self.init_database()
    
    def init_database(self):
        """Инициализация таблиц БД"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    email TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL,
                    telegram_id INTEGER UNIQUE,
                    telegram_username TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    last_login TIMESTAMP,
                    is_active BOOLEAN DEFAULT 1
                )
            """)
            
            conn.execute("""
                CREATE TABLE IF NOT EXISTS subscriptions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    plan_type TEXT NOT NULL,
                    status TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    expires_at TIMESTAMP,
                    stripe_subscription_id TEXT,
                    FOREIGN KEY (user_id) REFERENCES users (id)
                )
            """)
            
            conn.execute("""
                CREATE TABLE IF NOT EXISTS user_plans (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    plan_id TEXT NOT NULL,
                    symbol TEXT NOT NULL,
                    received_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    viewed BOOLEAN DEFAULT 0,
                    FOREIGN KEY (user_id) REFERENCES users (id)
                )
            """)
            
            conn.execute("""
                CREATE TABLE IF NOT EXISTS daily_plan_counts (
                    user_id INTEGER NOT NULL,
                    date TEXT NOT NULL,
                    count INTEGER DEFAULT 0,
                    PRIMARY KEY (user_id, date),
                    FOREIGN KEY (user_id) REFERENCES users (id)
                )
            """)
            
            conn.commit()
    
    def hash_password(self, password: str) -> str:
        """Хеширование пароля"""
        salt = secrets.token_hex(16)
        password_hash = hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), 100000)
        return f"{salt}:{password_hash.hex()}"
    
    def verify_password(self, password: str, password_hash: str) -> bool:
        """Проверка пароля"""
        try:
            salt, stored_hash = password_hash.split(':')
            password_hash_check = hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), 100000)
            return password_hash_check.hex() == stored_hash
        except:
            return False
    
    def create_user(self, email: str, password: str, telegram_id: Optional[int] = None, 
                   telegram_username: Optional[str] = None) -> Optional[User]:
        """Создание нового пользователя"""
        try:
            password_hash = self.hash_password(password)
            
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.execute("""
                    INSERT INTO users (email, password_hash, telegram_id, telegram_username)
                    VALUES (?, ?, ?, ?)
                """, (email, password_hash, telegram_id, telegram_username))
                
                user_id = cursor.lastrowid
                
                # Создаем бесплатную подписку по умолчанию
                self._create_free_subscription(conn, user_id)
                
                conn.commit()
                
                return self.get_user_by_id(user_id)
        except sqlite3.IntegrityError:
            return None  # Пользователь уже существует
    
    def _create_free_subscription(self, conn, user_id: int):
        """Создание бесплатной подписки"""
        conn.execute("""
            INSERT INTO subscriptions (user_id, plan_type, status)
            VALUES (?, ?, ?)
        """, (user_id, SubscriptionPlan.FREE.value, SubscriptionStatus.ACTIVE.value))
    
    def get_user_by_email(self, email: str) -> Optional[User]:
        """Получение пользователя по email"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("""
                SELECT * FROM users WHERE email = ? AND is_active = 1
            """, (email,))
            
            row = cursor.fetchone()
            if row:
                return User(
                    id=row['id'],
                    email=row['email'],
                    password_hash=row['password_hash'],
                    telegram_id=row['telegram_id'],
                    telegram_username=row['telegram_username'],
                    created_at=datetime.fromisoformat(row['created_at']),
                    last_login=datetime.fromisoformat(row['last_login']) if row['last_login'] else None,
                    is_active=bool(row['is_active'])
                )
            return None
    
    def get_user_by_id(self, user_id: int) -> Optional[User]:
        """Получение пользователя по ID"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("""
                SELECT * FROM users WHERE id = ? AND is_active = 1
            """, (user_id,))
            
            row = cursor.fetchone()
            if row:
                return User(
                    id=row['id'],
                    email=row['email'],
                    password_hash=row['password_hash'],
                    telegram_id=row['telegram_id'],
                    telegram_username=row['telegram_username'],
                    created_at=datetime.fromisoformat(row['created_at']),
                    last_login=datetime.fromisoformat(row['last_login']) if row['last_login'] else None,
                    is_active=bool(row['is_active'])
                )
            return None
    
    def get_user_by_telegram_id(self, telegram_id: int) -> Optional[User]:
        """Получение пользователя по Telegram ID"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("""
                SELECT * FROM users WHERE telegram_id = ? AND is_active = 1
            """, (telegram_id,))
            
            row = cursor.fetchone()
            if row:
                return User(
                    id=row['id'],
                    email=row['email'],
                    password_hash=row['password_hash'],
                    telegram_id=row['telegram_id'],
                    telegram_username=row['telegram_username'],
                    created_at=datetime.fromisoformat(row['created_at']),
                    last_login=datetime.fromisoformat(row['last_login']) if row['last_login'] else None,
                    is_active=bool(row['is_active'])
                )
            return None
    
    def authenticate_user(self, email: str, password: str) -> Optional[User]:
        """Аутентификация пользователя"""
        user = self.get_user_by_email(email)
        if user and self.verify_password(password, user.password_hash):
            # Обновляем время последнего входа
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("""
                    UPDATE users SET last_login = CURRENT_TIMESTAMP WHERE id = ?
                """, (user.id,))
                conn.commit()
            return user
        return None
    
    def get_user_subscription(self, user_id: int) -> Optional[Subscription]:
        """Получение активной подписки пользователя"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("""
                SELECT * FROM subscriptions 
                WHERE user_id = ? AND status = ?
                ORDER BY created_at DESC LIMIT 1
            """, (user_id, SubscriptionStatus.ACTIVE.value))
            
            row = cursor.fetchone()
            if row:
                return Subscription(
                    id=row['id'],
                    user_id=row['user_id'],
                    plan_type=SubscriptionPlan(row['plan_type']),
                    status=SubscriptionStatus(row['status']),
                    created_at=datetime.fromisoformat(row['created_at']),
                    expires_at=datetime.fromisoformat(row['expires_at']) if row['expires_at'] else None,
                    stripe_subscription_id=row['stripe_subscription_id']
                )
            return None
    
    def activate_trial(self, user_id: int, duration_days: int = 7) -> bool:
        """Активация trial подписки"""
        try:
            expires_at = datetime.now() + timedelta(days=duration_days)
            
            with sqlite3.connect(self.db_path) as conn:
                # Проверяем, не было ли уже trial
                cursor = conn.execute("""
                    SELECT id FROM subscriptions 
                    WHERE user_id = ? AND plan_type = 'trial'
                """, (user_id,))
                
                if cursor.fetchone():
                    return False  # Trial уже использован
                
                # Деактивируем текущую подписку
                conn.execute("""
                    UPDATE subscriptions 
                    SET status = 'cancelled' 
                    WHERE user_id = ? AND status = 'active'
                """, (user_id,))
                
                # Создаем trial подписку
                conn.execute("""
                    INSERT INTO subscriptions (user_id, plan_type, status, expires_at)
                    VALUES (?, 'trial', 'active', ?)
                """, (user_id, expires_at))
                
                conn.commit()
                return True
                
        except:
            return False

    def upgrade_to_pro(self, user_id: int, stripe_subscription_id: str, 
                      duration_days: int = 30) -> bool:
        """Апгрейд пользователя до Pro"""
        try:
            expires_at = datetime.now() + timedelta(days=duration_days)
            
            with sqlite3.connect(self.db_path) as conn:
                # Деактивируем старые подписки
                conn.execute("""
                    UPDATE subscriptions SET status = ?
                    WHERE user_id = ? AND status = ?
                """, (SubscriptionStatus.CANCELLED.value, user_id, SubscriptionStatus.ACTIVE.value))
                
                # Создаем Pro подписку
                conn.execute("""
                    INSERT INTO subscriptions (user_id, plan_type, status, expires_at, stripe_subscription_id)
                    VALUES (?, ?, ?, ?, ?)
                """, (user_id, SubscriptionPlan.PRO.value, SubscriptionStatus.ACTIVE.value, 
                     expires_at.isoformat(), stripe_subscription_id))
                
                conn.commit()
                return True
        except:
            return False
    
    def can_receive_plan(self, user_id: int) -> bool:
        """Проверка, может ли пользователь получить план сегодня"""
        subscription = self.get_user_subscription(user_id)
        if not subscription:
            return False
        
        # Pro и Trial пользователи могут получать безлимит
        if subscription.plan_type in [SubscriptionPlan.PRO, SubscriptionPlan.TRIAL]:
            # Проверяем, не истекла ли подписка
            if subscription.expires_at and subscription.expires_at < datetime.now():
                return False
            return True
        
        # Free пользователи - максимум 3 в день
        today = datetime.now().date().isoformat()
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("""
                SELECT count FROM daily_plan_counts 
                WHERE user_id = ? AND date = ?
            """, (user_id, today))
            
            row = cursor.fetchone()
            current_count = row[0] if row else 0
            
            return current_count < 3
    
    def record_plan_delivery(self, user_id: int, plan_id: str, symbol: str) -> bool:
        """Записать доставку плана пользователю"""
        try:
            today = datetime.now().date().isoformat()
            
            with sqlite3.connect(self.db_path) as conn:
                # Записываем план
                conn.execute("""
                    INSERT INTO user_plans (user_id, plan_id, symbol)
                    VALUES (?, ?, ?)
                """, (user_id, plan_id, symbol))
                
                # Обновляем счетчик на сегодня
                conn.execute("""
                    INSERT OR REPLACE INTO daily_plan_counts (user_id, date, count)
                    VALUES (?, ?, COALESCE((
                        SELECT count FROM daily_plan_counts 
                        WHERE user_id = ? AND date = ?
                    ), 0) + 1)
                """, (user_id, today, user_id, today))
                
                conn.commit()
                return True
        except:
            return False
    
    def get_user_stats(self, user_id: int) -> Dict:
        """Получить статистику пользователя"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            
            # Общая статистика планов
            cursor = conn.execute("""
                SELECT COUNT(*) as total_plans FROM user_plans WHERE user_id = ?
            """, (user_id,))
            total_plans = cursor.fetchone()['total_plans']
            
            # Планы за последние 7 дней
            week_ago = (datetime.now() - timedelta(days=7)).isoformat()
            cursor = conn.execute("""
                SELECT COUNT(*) as recent_plans FROM user_plans 
                WHERE user_id = ? AND received_at >= ?
            """, (user_id, week_ago))
            recent_plans = cursor.fetchone()['recent_plans']
            
            # Информация о подписке
            subscription = self.get_user_subscription(user_id)
            
            return {
                'total_plans': total_plans,
                'recent_plans': recent_plans,
                'subscription_plan': subscription.plan_type.value if subscription else 'none',
                'subscription_expires': subscription.expires_at.isoformat() if subscription and subscription.expires_at else None
            }

# Глобальный экземпляр
user_db = UserDatabase()

# === ФУНКЦИИ ДЛЯ TELEGRAM БОТА ===

def get_user_by_telegram_id(telegram_id: str) -> dict:
    """Получить пользователя по Telegram ID"""
    with sqlite3.connect(USER_DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.execute("""
            SELECT u.id, u.email, u.telegram_id, u.telegram_username, u.created_at,
                   s.plan_type, s.status as subscription_status
            FROM users u
            LEFT JOIN subscriptions s ON u.id = s.user_id AND s.status = 'active'
            WHERE u.telegram_id = ?
        """, (int(telegram_id),))
        
        result = cursor.fetchone()
        
        if result:
            return {
                'id': result['id'],
                'email': result['email'],
                'telegram_id': result['telegram_id'],
                'telegram_username': result['telegram_username'],
                'created_at': result['created_at'],
                'subscription_plan': result['plan_type'] or 'free',
                'subscription_status': result['subscription_status'] or 'inactive'
            }
        return None

def get_all_users_with_telegram() -> list:
    """Получить всех пользователей с Telegram ID"""
    with sqlite3.connect(USER_DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.execute("""
            SELECT u.id, u.email, u.telegram_id, u.telegram_username,
                   s.plan_type, s.status as subscription_status
            FROM users u
            LEFT JOIN subscriptions s ON u.id = s.user_id AND s.status = 'active'
            WHERE u.telegram_id IS NOT NULL
        """)
        
        results = cursor.fetchall()
        
        users = []
        for result in results:
            users.append({
                'id': result['id'],
                'email': result['email'],
                'telegram_id': result['telegram_id'],
                'telegram_username': result['telegram_username'],
                'subscription_plan': result['plan_type'] or 'free',
                'subscription_status': result['subscription_status'] or 'inactive'
            })
        
        return users

def update_user_subscription(user_id: int, plan: str, status: str = 'active') -> bool:
    """Обновить подписку пользователя"""
    try:
        expires_at = None
        if plan == 'pro':
            expires_at = datetime.now() + timedelta(days=30)  # 30 дней
            
        with sqlite3.connect(USER_DB_PATH) as conn:
            # Деактивируем старые подписки
            conn.execute("""
                UPDATE subscriptions 
                SET status = 'cancelled'
                WHERE user_id = ? AND status = 'active'
            """, (user_id,))
            
            # Создаем новую подписку
            conn.execute("""
                INSERT INTO subscriptions (user_id, plan_type, status, expires_at)
                VALUES (?, ?, ?, ?)
            """, (user_id, plan, status, expires_at))
            
            conn.commit()
            return True
    except Exception as e:
        print(f"Error updating subscription: {e}")
        return False
