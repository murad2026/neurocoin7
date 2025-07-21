import os
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters
from dotenv import load_dotenv

# Загружаем переменные окружения
load_dotenv()
TOKEN = os.getenv("TELEGRAM_TOKEN") or os.getenv("TELEGRAM_BOT_TOKEN")

# Шаблоны сигналов
FREE_SIGNAL = """
🚀 *Новый сигнал!*

*ID:* `123456`
*Тип вашей подписки:* Free (чтобы получить Pro нажми /pro)
*Вид:* *Short*
*Монета:* `BTCUSDT`
*Вход:* 2025-07-21 12:00:00 MSK — 2025-07-21 12:30:00 MSK
*Прогноз цена:* 100000.00
"""

PRO_SIGNAL = """
🚀 *Новый сигнал!*

*ID:* `987654`
*Тип вашей подписки:* Pro
*Вид:* *Long*
*Монета:* `ETHUSDT`
*Вход:* 2025-07-21 12:00:00 MSK — 2025-07-21 12:45:00 MSK
*Прогноз цена:* 6000.00

💰 *Рекомендуемая сумма:* 1000
⏱ *Оптимальное окно входа:* 45 мин
🎯 *Шанс успеха:* 92.3% - 80.45%
📊 *Историческая точность:* 98.7%

📡 Сопровождение сделки включено: вы получите результат автоматически после завершения окна входа.

📘 Команды:
/signals — получить сигналы
/status — проверить статус подписки
/help — помощь по боту
"""

# --- Команды-обработчики ---
async def start(update, context):
    await update.message.reply_text("🤖 Привет! Я слушаю команды.")

async def help_command(update, context):
    await update.message.reply_text("/start — запустить бота\n/help — помощь\n/signal_free — тест сигнала для Free\n/signal_pro — тест сигнала для Pro")

async def signal_free(update, context):
    await update.message.reply_text(FREE_SIGNAL, parse_mode='Markdown')

async def signal_pro(update, context):
    await update.message.reply_text(PRO_SIGNAL, parse_mode='Markdown')

async def echo(update, context):
    await update.message.reply_text(f"Вы написали: {update.message.text}")

if __name__ == "__main__":
    app = ApplicationBuilder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("signal_free", signal_free))
    app.add_handler(CommandHandler("signal_pro", signal_pro))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, echo))
    print("Telegram handler запущен. Жду команды в чате...")
    app.run_polling()
