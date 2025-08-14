"""
Простой Telegram бот для NeuroCoin
Работает стабильно без проблем с event loop
"""

import os
import json
import time
import requests
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
ADMIN_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")
QUEUE_PATH = os.getenv("TELEGRAM_QUEUE_PATH", "telegram_queue")
WEB_APP_URL = os.getenv("WEB_APP_URL", "https://neurocoin-webapp.onrender.com")
BOT_USERNAME = "NeuroCoinNotifierBot_bot"

def send_message(chat_id: str, text: str):
    """Отправить сообщение через Telegram API"""
    if not TOKEN:
        print("❌ TELEGRAM_BOT_TOKEN not set")
        return False
        
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    
    try:
        response = requests.post(
            url,
            json={
                "chat_id": chat_id,
                "text": text,
                "parse_mode": "Markdown"
            },
            timeout=10
        )
        response.raise_for_status()
        return True
    except Exception as e:
        print(f"❌ Failed to send message: {e}")
        return False

def format_trade_plan(entry: dict) -> str:
    """Форматирование торгового плана"""
    return f"""🧭 *Trade Plan* `{entry.get('symbol')}` ({entry.get('interval')})

*Direction:* {entry.get('direction')}
*Entry Zone:* {entry.get('entry_zone_low')} — {entry.get('entry_zone_high')} (current: {entry.get('entry_price')})
*Stop Loss:* {entry.get('stop_loss')}
*Take Profit 1:* {entry.get('take_profit_1')}
*Take Profit 2:* {entry.get('take_profit_2')}
*Risk/Reward:* {entry.get('rr1')} / {entry.get('rr2')}
*Position Size:* {entry.get('position_size')}
*Risk Amount:* ${entry.get('risk_amount')}
*ATR (volatility):* {entry.get('atr')}"""

def format_signal(entry: dict) -> str:
    """Форматирование сигнала для Free пользователей"""
    return f"""🚀 *Signal* `{entry.get('symbol')}` ({entry.get('interval')})

*Direction:* {entry.get('direction')}
*Entry Zone:* {entry.get('entry_zone_low')} — {entry.get('entry_zone_high')}
*Stop Loss:* {entry.get('stop_loss')}
*Take Profit:* {entry.get('take_profit_1')}

💎 *Upgrade to PRO* for full trade plans with position sizing!
Visit: {WEB_APP_URL}"""

def process_queue():
    """Обработка очереди сообщений"""
    if not os.path.isdir(QUEUE_PATH):
        print(f"📁 Queue directory not found: {QUEUE_PATH}")
        return
    
    files = sorted([f for f in os.listdir(QUEUE_PATH) if f.endswith('.json')])
    
    if not files:
        print("📭 No messages in queue")
        return
    
    print(f"📬 Processing {len(files)} messages...")
    
    for filename in files:
        filepath = os.path.join(QUEUE_PATH, filename)
        
        try:
            with open(filepath, 'r') as f:
                entry = json.load(f)
            
            message_type = entry.get('type', 'signal')
            
            # Форматируем сообщение
            if message_type == 'trade_plan':
                text = format_trade_plan(entry)
            elif message_type == 'daily_report':
                text = entry.get('text', 'Daily report')
            else:
                text = format_signal(entry)
            
            # Отправляем админу
            if ADMIN_CHAT_ID:
                success = send_message(ADMIN_CHAT_ID, text)
                if success:
                    print(f"✅ Sent {filename} to admin")
                else:
                    print(f"❌ Failed to send {filename}")
                    continue
            
            # TODO: Здесь можно добавить отправку всем пользователям с Telegram ID
            # Для этого нужно интегрировать с user_db.py
            
            # Удаляем файл после успешной отправки
            os.remove(filepath)
            print(f"🗑️ Removed {filename}")
            
        except Exception as e:
            print(f"❌ Error processing {filename}: {e}")
            continue

def main():
    """Главная функция"""
    print("🤖 NeuroCoin Telegram Bot (Simple) started...")
    print(f"📁 Queue path: {QUEUE_PATH}")
    print(f"👨‍💼 Admin chat ID: {ADMIN_CHAT_ID}")
    print(f"🌐 Web app URL: {WEB_APP_URL}")
    
    if not TOKEN:
        print("❌ TELEGRAM_BOT_TOKEN not found!")
        print("🔧 Please set environment variables:")
        print("   - TELEGRAM_BOT_TOKEN")
        print("   - TELEGRAM_CHAT_ID") 
        return
    
    if not ADMIN_CHAT_ID:
        print("❌ TELEGRAM_CHAT_ID not found!")
        return
    
    # Основной цикл обработки
    while True:
        try:
            process_queue()
            time.sleep(10)  # Проверяем каждые 10 секунд
        except KeyboardInterrupt:
            print("\n👋 Bot stopped by user")
            break
        except Exception as e:
            print(f"❌ Unexpected error: {e}")
            time.sleep(30)  # Ждем дольше при ошибке

if __name__ == "__main__":
    main()
