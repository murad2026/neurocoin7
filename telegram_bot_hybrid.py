"""
Гибридный Telegram бот для NeuroCoin
- Обрабатывает команды через webhook
- Отправляет сообщения из очереди
- Стабильно работает без event loop проблем
"""

import os
import json
import time
import requests
import threading
from datetime import datetime
from dotenv import load_dotenv
from flask import Flask, request, jsonify

load_dotenv()

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
ADMIN_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")
QUEUE_PATH = os.getenv("TELEGRAM_QUEUE_PATH", "telegram_queue")
WEB_APP_URL = os.getenv("WEB_APP_URL", "https://neurocoin-webapp.onrender.com")
WEBHOOK_URL = os.getenv("WEBHOOK_URL", "")  # Для webhook режима

app = Flask(__name__)

@app.route('/')
def home():
    """Корневая страница бота"""
    return jsonify({
        "status": "running",
        "service": "NeuroCoin Telegram Bot",
        "version": "1.0",
        "webhook_url": f"{WEBHOOK_URL}/webhook",
        "timestamp": datetime.now().isoformat()
    })

def send_message(chat_id: str, text: str, parse_mode="Markdown"):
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
                "parse_mode": parse_mode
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

def handle_start_command(chat_id: str, username: str = None):
    """Обработка команды /start"""
    welcome_text = f"""🚀 *Welcome to NeuroCoin Trade-Plan Copilot!*

I'm your AI trading assistant that generates professional trade plans with:
• Entry zones & stop losses
• Take profit levels  
• Position sizing
• Risk management

*Commands:*
/help - Show all commands
/status - Check your subscription
/upgrade - Get PRO access
/web - Open web dashboard

*Get started:* Visit {WEB_APP_URL} to register and upgrade to PRO!"""
    
    send_message(chat_id, welcome_text)

def handle_help_command(chat_id: str):
    """Обработка команды /help"""
    help_text = f"""🤖 *NeuroCoin Bot Commands:*

/start - Welcome message
/help - This help message  
/status - Check subscription status
/upgrade - Upgrade to PRO
/web - Open web dashboard
/about - About the service

*PRO Features:*
• Full trade plans with position sizing
• Risk/reward calculations
• Advanced analytics
• Priority support

Visit: {WEB_APP_URL}"""
    
    send_message(chat_id, help_text)

def handle_status_command(chat_id: str):
    """Обработка команды /status"""
    # TODO: Интегрировать с базой пользователей
    status_text = f"""📊 *FREE Plan*

Upgrade to PRO for:
• Full trade plans with position sizing
• Advanced risk management
• Priority signals

Visit: {WEB_APP_URL}"""
    
    send_message(chat_id, status_text)

def handle_upgrade_command(chat_id: str):
    """Обработка команды /upgrade"""
    upgrade_text = f"""💎 *Upgrade to PRO*

*PRO Features:*
• Full trade plans with entry/SL/TP
• Position sizing calculations  
• Risk amount recommendations
• Advanced analytics dashboard
• Priority support

*Price:* $15 USDT (TRON network)

Visit: {WEB_APP_URL}/upgrade-to-pro"""
    
    send_message(chat_id, upgrade_text)

def handle_web_command(chat_id: str):
    """Обработка команды /web"""
    web_text = f"""🌐 *NeuroCoin Web Dashboard*

Access your account at:
{WEB_APP_URL}

*Features:*
• View trade plans
• Manage subscription
• Analytics dashboard
• Payment history"""
    
    send_message(chat_id, web_text)

def handle_about_command(chat_id: str):
    """Обработка команды /about"""
    about_text = """🧠 *About NeuroCoin*

NeuroCoin is an AI-powered Trade-Plan Copilot that helps traders:

• Generate disciplined trade plans
• Manage risk effectively  
• Calculate proper position sizes
• Follow systematic approach

*Technology:*
• Machine Learning price prediction
• Technical analysis indicators
• Sentiment analysis
• On-chain metrics

*Mission:* Help traders become more disciplined and profitable through systematic trade planning."""
    
    send_message(chat_id, about_text)

@app.route('/webhook', methods=['POST'])
def webhook():
    """Webhook для обработки сообщений от Telegram"""
    try:
        update = request.get_json()
        
        if 'message' in update:
            message = update['message']
            chat_id = str(message['chat']['id'])
            username = message['from'].get('username', 'Unknown')
            
            if 'text' in message:
                text = message['text'].strip()
                
                # Обработка команд
                if text == '/start':
                    handle_start_command(chat_id, username)
                elif text == '/help':
                    handle_help_command(chat_id)
                elif text == '/status':
                    handle_status_command(chat_id)
                elif text == '/upgrade':
                    handle_upgrade_command(chat_id)
                elif text == '/web':
                    handle_web_command(chat_id)
                elif text == '/about':
                    handle_about_command(chat_id)
                else:
                    # Неизвестная команда
                    send_message(chat_id, "🤖 I don't understand that command. Use /help to see available commands.")
        
        return jsonify({"ok": True})
        
    except Exception as e:
        print(f"❌ Webhook error: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/health')
def health():
    """Health check endpoint"""
    return jsonify({"status": "ok", "bot": "NeuroCoin Hybrid Bot"})

def process_queue():
    """Обработка очереди сообщений (в отдельном потоке)"""
    while True:
        try:
            if not os.path.isdir(QUEUE_PATH):
                time.sleep(10)
                continue
            
            files = sorted([f for f in os.listdir(QUEUE_PATH) if f.endswith('.json')])
            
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
                            os.remove(filepath)
                        else:
                            print(f"❌ Failed to send {filename}")
                    
                except Exception as e:
                    print(f"❌ Error processing {filename}: {e}")
                    continue
            
            time.sleep(10)  # Проверяем каждые 10 секунд
            
        except Exception as e:
            print(f"❌ Queue processing error: {e}")
            time.sleep(30)

def set_webhook():
    """Установить webhook для бота"""
    if not TOKEN or not WEBHOOK_URL:
        print("❌ TOKEN or WEBHOOK_URL not set - skipping webhook setup")
        return False
    
    url = f"https://api.telegram.org/bot{TOKEN}/setWebhook"
    webhook_url = f"{WEBHOOK_URL}/webhook"
    
    # Попробуем без прокси сначала, потом с прокси
    for attempt in [False, True]:
        try:
            if attempt:
                # Второй раз пробуем с прокси
                proxies = {
                    'http': os.getenv('HTTP_PROXY'),
                    'https': os.getenv('HTTPS_PROXY')
                }
                if not (proxies.get('http') or proxies.get('https')):
                    break  # Нет прокси - не пробуем
                print("🔄 Retrying with proxy...")
                response = requests.post(url, json={"url": webhook_url}, proxies=proxies, timeout=10)
            else:
                # Первый раз без прокси
                response = requests.post(url, json={"url": webhook_url}, timeout=10)
            
            response.raise_for_status()
            result = response.json()
            if result.get('ok'):
                print(f"✅ Webhook set successfully: {webhook_url}")
                return True
            else:
                print(f"❌ Failed to set webhook: {result}")
                if not attempt:  # Если первый раз - попробуем еще раз
                    continue
                return False
                
        except Exception as e:
            print(f"❌ Error setting webhook (attempt {attempt + 1}): {e}")
            if not attempt:  # Если первый раз - попробуем еще раз
                continue
            print("⚠️ Webhook setup failed, bot will work in polling mode")
            return False
    
    return False

if __name__ == "__main__":
    print("🤖 NeuroCoin Hybrid Bot starting...")
    print(f"📁 Queue path: {QUEUE_PATH}")
    print(f"👨‍💼 Admin chat ID: {ADMIN_CHAT_ID}")
    print(f"🌐 Web app URL: {WEB_APP_URL}")
    
    if not TOKEN:
        print("❌ TELEGRAM_BOT_TOKEN not found!")
        exit(1)
    
    # Запускаем обработку очереди в отдельном потоке
    queue_thread = threading.Thread(target=process_queue, daemon=True)
    queue_thread.start()
    print("📬 Queue processor started")
    
    # Устанавливаем webhook если есть URL
    if WEBHOOK_URL:
        set_webhook()
        print("🌐 Running in webhook mode")
    else:
        print("📱 Running in polling mode (webhook URL not set)")
    
    # Запускаем Flask сервер
    try:
        port = int(os.getenv('PORT', 5000))
    except ValueError:
        print("⚠️ Invalid PORT value, using default 5000")
        port = 5000
    app.run(host='0.0.0.0', port=port, debug=False)
