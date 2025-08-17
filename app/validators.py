"""
Валидаторы входных данных для NeuroCoin
"""
import re
from typing import Optional, Tuple

def validate_email(email: str) -> Tuple[bool, Optional[str]]:
    """Валидация email адреса"""
    if not email:
        return False, "Email обязателен"
    
    if len(email) > 254:
        return False, "Email слишком длинный"
    
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    if not re.match(pattern, email):
        return False, "Неверный формат email"
    
    return True, None

def validate_password(password: str) -> Tuple[bool, Optional[str]]:
    """Валидация пароля"""
    if not password:
        return False, "Пароль обязателен"
    
    if len(password) < 8:
        return False, "Пароль должен содержать минимум 8 символов"
    
    if len(password) > 128:
        return False, "Пароль слишком длинный"
    
    if not re.search(r'[A-Za-z]', password):
        return False, "Пароль должен содержать буквы"
    
    if not re.search(r'\d', password):
        return False, "Пароль должен содержать цифры"
    
    return True, None

def validate_crypto_address(address: str, network: str = "tron") -> Tuple[bool, Optional[str]]:
    """Валидация криптовалютного адреса"""
    if not address:
        return False, "Адрес обязателен"
    
    if network.lower() == "tron":
        # TRON адреса начинаются с T и имеют длину 34 символа
        if not address.startswith('T'):
            return False, "TRON адрес должен начинаться с 'T'"
        
        if len(address) != 34:
            return False, "TRON адрес должен содержать 34 символа"
        
        if not re.match(r'^T[A-Za-z0-9]{33}$', address):
            return False, "Неверный формат TRON адреса"
    
    return True, None

def validate_tx_hash(tx_hash: str) -> Tuple[bool, Optional[str]]:
    """Валидация хеша транзакции"""
    if not tx_hash:
        return False, "Хеш транзакции обязателен"
    
    if len(tx_hash) != 64:
        return False, "Хеш транзакции должен содержать 64 символа"
    
    if not re.match(r'^[a-fA-F0-9]{64}$', tx_hash):
        return False, "Неверный формат хеша транзакции"
    
    return True, None

def validate_amount(amount_str: str, min_amount: float = 0.01, max_amount: float = 10000) -> Tuple[bool, Optional[str], Optional[float]]:
    """Валидация суммы"""
    if not amount_str:
        return False, "Сумма обязательна", None
    
    try:
        amount = float(amount_str)
    except ValueError:
        return False, "Неверный формат суммы", None
    
    if amount < min_amount:
        return False, f"Минимальная сумма: {min_amount}", None
    
    if amount > max_amount:
        return False, f"Максимальная сумма: {max_amount}", None
    
    return True, None, amount

def sanitize_input(text: str, max_length: int = 1000) -> str:
    """Очистка пользовательского ввода"""
    if not text:
        return ""
    
    # Удаляем HTML теги
    text = re.sub(r'<[^>]+>', '', text)
    
    # Удаляем лишние пробелы
    text = re.sub(r'\s+', ' ', text).strip()
    
    # Ограничиваем длину
    if len(text) > max_length:
        text = text[:max_length]
    
    return text

def validate_symbol(symbol: str) -> Tuple[bool, Optional[str]]:
    """Валидация торгового символа"""
    if not symbol:
        return False, "Символ обязателен"
    
    # Стандартные криптовалютные пары
    pattern = r'^[A-Z]{2,10}USDT?$'
    if not re.match(pattern, symbol.upper()):
        return False, "Неверный формат символа (например: BTCUSDT)"
    
    # Проверяем на известные символы
    allowed_symbols = {
        'BTCUSDT', 'ETHUSDT', 'BNBUSDT', 'ADAUSDT', 'SOLUSDT',
        'DOTUSDT', 'MATICUSDT', 'LINKUSDT', 'AVAXUSDT', 'NEARUSDT',
        'ATOMUSDT', 'LTCUSDT', 'XRPUSDT', 'DOGEUSDT'
    }
    
    if symbol.upper() not in allowed_symbols:
        return False, f"Символ {symbol} не поддерживается"
    
    return True, None

def validate_risk_percent(risk_str: str) -> Tuple[bool, Optional[str], Optional[float]]:
    """Валидация процента риска"""
    if not risk_str:
        return False, "Процент риска обязателен", None
    
    try:
        risk = float(risk_str)
    except ValueError:
        return False, "Неверный формат процента риска", None
    
    if risk < 0.1:
        return False, "Минимальный риск: 0.1%", None
    
    if risk > 10.0:
        return False, "Максимальный риск: 10%", None
    
    return True, None, risk

def validate_balance(balance_str: str) -> Tuple[bool, Optional[str], Optional[float]]:
    """Валидация баланса"""
    if not balance_str:
        return False, "Баланс обязателен", None
    
    try:
        balance = float(balance_str)
    except ValueError:
        return False, "Неверный формат баланса", None
    
    if balance < 100:
        return False, "Минимальный баланс: $100", None
    
    if balance > 1000000:
        return False, "Максимальный баланс: $1,000,000", None
    
    return True, None, balance
