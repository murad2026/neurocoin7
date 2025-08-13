# 🚀 Деплой NeuroCoin на Render

## 📋 Пошаговая инструкция

### 1. Подготовка GitHub репозитория

```bash
# Инициализируем git (если еще не сделано)
git init
git add .
git commit -m "Initial commit: NeuroCoin Trade-Plan Copilot"

# Создаем репозиторий на GitHub и пушим
git remote add origin https://github.com/YOUR_USERNAME/neurocoin7.git
git branch -M main
git push -u origin main
```

### 2. Создание аккаунта на Render

1. Перейти на https://render.com
2. Зарегистрироваться через GitHub
3. Подключить GitHub репозиторий

### 3. Создание Blueprint

1. В Render Dashboard нажать **"New +"**
2. Выбрать **"Blueprint"**
3. Подключить GitHub репозиторий `neurocoin7`
4. Render автоматически найдет `render.yaml`

### 4. Настройка переменных окружения

В Render Dashboard для каждого сервиса добавить:

```
TELEGRAM_BOT_TOKEN=your_bot_token_here
TELEGRAM_CHAT_ID=your_chat_id_here
FEATURE_DEGRADED=1
```

Опционально (если используете прокси):
```
HTTP_PROXY=your_proxy_url
HTTPS_PROXY=your_proxy_url
```

### 5. Деплой сервисов

Render автоматически создаст:

- **neurocoin-api** (Web Service) - основной API
- **neurocoin-telegram** (Background Worker) - отправка сообщений
- **neurocoin-outcomes** (Background Worker) - оценка результатов
- **neurocoin-quality** (Cron Job) - генерация качественных планов 3x в день
- **neurocoin-report** (Cron Job) - ежедневные отчеты

### 6. Проверка работы

После деплоя проверить:

```bash
# Health check
curl https://your-app.onrender.com/health

# Генерация торгового плана
curl "https://your-app.onrender.com/trade_plan/BTCUSDT?balance=2000&risk=1.5"

# Основной статус
curl https://your-app.onrender.com/
```

### 7. Мониторинг

В Render Dashboard можно:
- Просматривать логи каждого сервиса
- Перезапускать сервисы
- Изменять переменные окружения
- Масштабировать ресурсы

## 📊 Архитектура на Render

```
┌─────────────────┐    ┌──────────────────┐
│   Web Service   │    │  Background      │
│   (neurocoin-   │    │  Workers         │
│    api)         │    │  - telegram      │
│                 │    │  - outcomes      │
│   Port: 10000   │    └──────────────────┘
└─────────────────┘              │
         │                       │
         ▼                       ▼
┌─────────────────┐    ┌──────────────────┐
│   SQLite DB     │    │   Cron Jobs      │
│   (persistent)  │    │  - quality       │
│                 │    │  - reports       │
└─────────────────┘    └──────────────────┘
```

## 💰 Стоимость

- **Web Service**: $7/месяц (512MB RAM)
- **Background Workers**: $7/месяц каждый
- **Cron Jobs**: Бесплатно
- **Итого**: ~$21/месяц за полную автоматизацию

## 🔧 Troubleshooting

### Если API не отвечает:
```bash
# Проверить логи в Render Dashboard
# Или перезапустить сервис
```

### Если Telegram не работает:
- Проверить переменные окружения
- Убедиться, что токен и chat_id правильные
- Проверить логи telegram worker'а

### Если база данных пустая:
- Проверить, что директория `data/` создана
- Перезапустить API сервис для инициализации БД

## 🚀 После деплоя

Система будет работать полностью автономно:
- Генерировать качественные торговые планы
- Отправлять их в Telegram  
- Оценивать результаты
- Строить статистику
- Отправлять ежедневные отчеты

**Готово к коммерческому использованию!** 💰
