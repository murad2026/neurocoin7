# 📊 Настройка Google Analytics для NeuroCoin

## 🔧 Шаги для настройки:

### 1. Создание Google Analytics аккаунта
1. Перейдите на https://analytics.google.com/
2. Создайте новый аккаунт для NeuroCoin
3. Добавьте новое свойство (Property) для веб-сайта
4. Получите Measurement ID (формат: G-XXXXXXXXXX)

### 2. Замена Measurement ID
В файле `templates/base.html` замените:
```javascript
gtag('config', 'G-XXXXXXXXXX', {
```
На ваш реальный Measurement ID:
```javascript
gtag('config', 'G-YOUR-REAL-ID', {
```

### 3. Настройка целей (Goals) в GA4
Создайте следующие события для отслеживания конверсий:

#### 🎯 Основные конверсии:
- **register_hero_button** - клик по регистрации на главной
- **register_completed** - успешная регистрация
- **upgrade_dashboard_button** - клик по обновлению в дашборде
- **payment_initiated** - начало процесса оплаты
- **payment_completed** - успешная оплата

#### 📈 Engagement события:
- **telegram_bot** - переход к Telegram боту
- **disclaimer** - просмотр дисклеймера
- **copilot_opened** - открытие AI Copilot
- **plan_copied** - копирование торгового плана

### 4. Добавление в переменные окружения
Для удобства можно добавить в `web_app.py`:
```python
GOOGLE_ANALYTICS_ID = os.getenv('GOOGLE_ANALYTICS_ID', 'G-XXXXXXXXXX')
```

И передавать в шаблон:
```python
return render_template('base.html', ga_id=GOOGLE_ANALYTICS_ID)
```

### 5. Отслеживание конверсий
Уже настроенные события:
- ✅ Регистрация (главная страница)
- ✅ Обновление до Pro (дашборд)
- ✅ Функция trackEvent() готова к использованию

### 6. Дополнительные метрики
Для более детального анализа можно добавить:
- Время на странице
- Scroll tracking
- Отслеживание ошибок
- A/B тестирование

## 📊 Ключевые метрики для отслеживания:

### Воронка конверсий:
1. **Посетители** → Главная страница
2. **Заинтересованные** → Просмотр результатов/дашборда
3. **Зарегистрированные** → Создание аккаунта
4. **Активные** → Получение первого плана
5. **Платящие** → Обновление до Pro

### KPI метрики:
- **Conversion Rate** (регистрация): цель >3%
- **Trial-to-Paid Rate**: цель >15%
- **Monthly Active Users (MAU)**
- **Average Revenue Per User (ARPU)**
- **Customer Lifetime Value (LTV)**
- **Customer Acquisition Cost (CAC)**

## 🚀 Готово к запуску!
После замены Measurement ID система аналитики будет полностью функциональна.
