FROM python:3.11-slim

WORKDIR /app

# Установка системных зависимостей
RUN apt-get update && apt-get install -y \
    sqlite3 \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Копирование requirements и установка Python зависимостей
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Копирование всего проекта
COPY . .

# Создание необходимых директорий
RUN mkdir -p data logs reports telegram_queue

# Инициализация базы данных
RUN python -c "from app.db import init_db; init_db()"

# Переменные окружения по умолчанию
ENV FEATURE_DEGRADED=1
ENV PORT=10000

# Expose порт
EXPOSE 10000

# Запуск через gunicorn (main.py = Flask app + APScheduler)
CMD ["gunicorn", "main:app", "--bind", "0.0.0.0:10000", "--workers", "2", "--timeout", "120"]
