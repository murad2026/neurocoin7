import os
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters, ContextTypes

load_dotenv()

TELEGRAM_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Привет! Я бот NeuroCoin.\n\n"
        "Доступные команды:\n"
        "/start - приветствие\n"
        "/help - помощь\n"
        "/signals - получить сигналы\n"
        "/upgrade - информация о PRO подписке"
    )

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Вот список команд:\n"
        "/start - приветствие\n"
        "/help - помощь\n"
        "/signals - получить сигналы\n"
        "/upgrade - информация о PRO подписке"
    )

async def signals_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # Тут логика для отправки сигналов
    await update.message.reply_text("Здесь будут ваши торговые сигналы.")

async def upgrade_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Информация о PRO подписке: ...")

async def echo_all(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # Отвечаем списком команд при любом сообщении
    await help_command(update, context)

def main():
    app = ApplicationBuilder().token(TELEGRAM_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("signals", signals_command))
    app.add_handler(CommandHandler("upgrade", upgrade_command))

    # Отвечать на любые другие сообщения списком команд
    app.add_handler(MessageHandler(filters.TEXT & (~filters.COMMAND), echo_all))

    print("Бот запущен и слушает команды...")
    app.run_polling()

if __name__ == "__main__":
    main()

