"""
Интегрированный Telegram бот для NeuroCoin
Объединяет функции бота и воркера очереди
Интегрирован с системой пользователей и подписок
"""

import os
import re
import asyncio
import json
import requests
from datetime import datetime
from dotenv import load_dotenv
from telegram import Update, Bot
from telegram.ext import (
    ApplicationBuilder, CommandHandler, MessageHandler,
    ContextTypes, filters
)

# Импортируем функции работы с пользователями
import sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from app.user_db import get_user_by_telegram_id, update_user_subscription

load_dotenv()

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
ADMIN_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")  # admin Telegram chat ID
QUEUE_PATH = os.getenv("TELEGRAM_QUEUE_PATH") or "telegram_queue"
CHECK_INTERVAL = 10  # seconds
WEB_APP_URL = os.getenv("WEB_APP_URL", "https://neurocoin-webapp.onrender.com")

def escape_markdown_v2(text):
    """Экранирование спецсимволов MarkdownV2 для Telegram"""
    escape_chars = r'_*[]()~`>#+-=|{}.!'
    return re.sub(r'([%s])' % re.escape(escape_chars), r'\\\1', text)

def get_user_status(telegram_id: str) -> str:
    """Получить статус пользователя из базы данных"""
    try:
        user = get_user_by_telegram_id(telegram_id)
        if user and user.get('subscription_status') == 'active':
            return user.get('subscription_plan', 'free')
        return 'free'
    except Exception as e:
        print(f"Error getting user status: {e}")
        return 'free'

def format_trade_plan(entry: dict) -> str:
    """Форматирование торгового плана"""
    return (
        f"🧭 *Trade Plan* `{entry.get('symbol')}` ({entry.get('interval')})\n\n"
        f"*Direction:* {entry.get('direction')}\n"
        f"*Entry Zone:* {entry.get('entry_zone_low')} — {entry.get('entry_zone_high')} (current: {entry.get('entry_price')})\n"
        f"*Stop Loss:* {entry.get('stop_loss')}\n"
        f"*Take Profit 1:* {entry.get('take_profit_1')}\n"
        f"*Take Profit 2:* {entry.get('take_profit_2')}\n"
        f"*Risk/Reward:* {entry.get('rr1')} / {entry.get('rr2')}\n"
        f"*Position Size:* {entry.get('position_size')}\n"
        f"*Risk Amount:* ${entry.get('risk_amount')}\n"
        f"*ATR (volatility):* {entry.get('atr')}"
    )

def format_signal(entry: dict, is_pro: bool = False) -> str:
    """Форматирование сигнала"""
    if is_pro:
        return format_trade_plan(entry)  # Pro пользователи получают полные планы
    else:
        return (
            f"🚀 *Signal* `{entry.get('symbol')}` ({entry.get('interval')})\n\n"
            f"*Direction:* {entry.get('direction')}\n"
            f"*Entry Zone:* {entry.get('entry_zone_low')} — {entry.get('entry_zone_high')}\n"
            f"*Stop Loss:* {entry.get('stop_loss')}\n"
            f"*Take Profit:* {entry.get('take_profit_1')}\n\n"
            f"💎 *Upgrade to PRO* for full trade plans with position sizing!\n"
            f"Visit: {WEB_APP_URL}"
        )

async def process_queue():
    """Обработка очереди сообщений"""
    bot = Bot(token=TOKEN)
    while True:
        try:
            if not os.path.isdir(QUEUE_PATH):
                os.makedirs(QUEUE_PATH, exist_ok=True)
            
            files = sorted([f for f in os.listdir(QUEUE_PATH) if f.endswith(".json")])
            if not files:
                await asyncio.sleep(CHECK_INTERVAL)
                continue

            for file in files:
                full_path = os.path.join(QUEUE_PATH, file)
                try:
                    with open(full_path, "r") as f:
                        entry = json.load(f)

                    etype = entry.get("type", "signal")
                    
                    # Получаем всех пользователей с Telegram ID
                    from app.user_db import get_all_users_with_telegram
                    users = get_all_users_with_telegram()
                    
                    # Добавляем админа
                    target_chat_ids = {ADMIN_CHAT_ID}
                    for user in users:
                        if user.get('telegram_id'):
                            target_chat_ids.add(str(user['telegram_id']))

                    # Отправляем сообщения
                    for chat_id in target_chat_ids:
                        try:
                            status = get_user_status(chat_id)
                            is_pro = status == "pro"
                            
                            if etype == "trade_plan":
                                message = format_trade_plan(entry)
                            elif etype == "daily_report":
                                message = entry.get('text', 'Daily report')
                            else:
                                message = format_signal(entry, is_pro)
                                
                            await bot.send_message(
                                chat_id=int(chat_id), 
                                text=message, 
                                parse_mode="Markdown"
                            )
                        except Exception as e:
                            print(f"Failed to send to {chat_id}: {e}")
                            continue

                    # Удаляем файл после успешной отправки
                    os.remove(full_path)
                    print(f"Processed and removed {file}")
                    
                except Exception as e:
                    print(f"Error processing {file}: {e}")
                    continue

        except Exception as e:
            print(f"Queue processing error: {e}")
        
        await asyncio.sleep(CHECK_INTERVAL)

# === КОМАНДЫ БОТА ===

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /start"""
    telegram_id = str(update.effective_user.id)
    username = update.effective_user.username or "Unknown"
    
    # Регистрируем пользователя если его нет
    try:
        user = get_user_by_telegram_id(telegram_id)
        if not user:
            # Создаем временную запись пользователя
            print(f"New Telegram user: {telegram_id} (@{username})")
    except Exception as e:
        print(f"Error checking user: {e}")
    
    welcome_text = f"""
🚀 *Welcome to NeuroCoin Trade-Plan Copilot!*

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

*Get started:* Visit {WEB_APP_URL} to register and upgrade to PRO!
"""
    
    await update.message.reply_text(welcome_text, parse_mode="Markdown")

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /help"""
    help_text = """
🤖 *NeuroCoin Bot Commands:*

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

Visit: {WEB_APP_URL}
""".format(WEB_APP_URL=WEB_APP_URL)
    
    await update.message.reply_text(help_text, parse_mode="Markdown")

async def status_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /status"""
    telegram_id = str(update.effective_user.id)
    status = get_user_status(telegram_id)
    
    if status == "pro":
        status_text = "✅ *PRO Subscription Active*\n\nYou have access to all features!"
    else:
        status_text = f"""
📊 *FREE Plan*

Upgrade to PRO for:
• Full trade plans with position sizing
• Advanced risk management
• Priority signals

Visit: {WEB_APP_URL}
"""
    
    await update.message.reply_text(status_text, parse_mode="Markdown")

async def upgrade_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /upgrade"""
    upgrade_text = f"""
💎 *Upgrade to PRO*

*PRO Features:*
• Full trade plans with entry/SL/TP
• Position sizing calculations  
• Risk amount recommendations
• Advanced analytics dashboard
• Priority support

*Price:* $15 USDT (TRON network)

Visit: {WEB_APP_URL}/upgrade-to-pro
"""
    
    await update.message.reply_text(upgrade_text, parse_mode="Markdown")

async def web_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /web"""
    web_text = f"""
🌐 *NeuroCoin Web Dashboard*

Access your account at:
{WEB_APP_URL}

*Features:*
• View trade plans
• Manage subscription
• Analytics dashboard
• Payment history
"""
    
    await update.message.reply_text(web_text, parse_mode="Markdown")

async def about_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /about"""
    about_text = """
🧠 *About NeuroCoin*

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

*Mission:* Help traders become more disciplined and profitable through systematic trade planning.
"""
    
    await update.message.reply_text(about_text, parse_mode="Markdown")

async def echo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка неизвестных сообщений"""
    await update.message.reply_text(
        "🤖 I don't understand that command. Use /help to see available commands."
    )

async def main():
    """Главная функция бота"""
    if not TOKEN:
        print("❌ TELEGRAM_BOT_TOKEN not found in environment variables!")
        print("🔧 Please set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID")
        print("💡 For production, these should be set in Render environment variables")
        return
    
    if not ADMIN_CHAT_ID:
        print("❌ TELEGRAM_CHAT_ID not found in environment variables!")
        print("🔧 Please set TELEGRAM_CHAT_ID")
        return
    
    app = ApplicationBuilder().token(TOKEN).build()

    # Регистрируем команды
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("status", status_command))
    app.add_handler(CommandHandler("upgrade", upgrade_command))
    app.add_handler(CommandHandler("web", web_command))
    app.add_handler(CommandHandler("about", about_command))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, echo))

    print("🤖 NeuroCoin Telegram Bot started...")
    print(f"📁 Queue path: {QUEUE_PATH}")
    print(f"👨‍💼 Admin chat ID: {ADMIN_CHAT_ID}")
    
    # Запускаем обработку очереди
    asyncio.create_task(process_queue())
    
    # Запускаем бота
    await app.run_polling()

if __name__ == "__main__":
    try:
        # Проверяем, есть ли уже запущенный event loop
        loop = asyncio.get_event_loop()
        if loop.is_running():
            # Если loop уже запущен, создаем задачу
            import nest_asyncio
            nest_asyncio.apply()
            asyncio.run(main())
        else:
            asyncio.run(main())
    except RuntimeError:
        # Fallback для случаев когда loop закрыт или недоступен
        asyncio.run(main())
