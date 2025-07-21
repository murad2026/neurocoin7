import time
import logging
from apscheduler.schedulers.background import BackgroundScheduler
from final_accuracy import evaluate_prediction_accuracy

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)

# Список символов для переобучения
SYMBOLS = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "ADAUSDT"]

def retrain_models():
    logging.info("🚀 Начинается автоматическое переобучение моделей...")
    for symbol in SYMBOLS:
        try:
            df = fetch_data(symbol)
            _, _, accuracy = train_or_load_model(df, symbol, optimize=True)
            logging.info(f"✅ Модель для {symbol} переобучена. Точность: {accuracy:.2f}%")
        except Exception as e:
            logging.error(f"❌ Ошибка при переобучении {symbol}: {e}")
    logging.info("🏁 Переобучение всех моделей завершено.")

if __name__ == "__main__":
    logging.info("🧠 Оценка предсказаний за прошедший период...")
    evaluate_prediction_accuracy()
    logging.info("✅ Оценка завершена.")

    scheduler = BackgroundScheduler()
    scheduler.add_job(retrain_models, 'interval', hours=6)
    scheduler.start()
    logging.info("⚙️ APScheduler запущен. Автоматическое переобучение настроено.")

    try:
        while True:
            time.sleep(1)
    except (KeyboardInterrupt, SystemExit):
        scheduler.shutdown()
        logging.info("🛑 Остановлено вручную")
