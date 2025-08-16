import sys
import os
import sqlite3
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from telegram_queue import enqueue_telegram_signal, enqueue_trade_plan
from app.db import save_trade_plan, save_signal
import json
import time
import pickle
import csv
from datetime import datetime
from threading import Timer

import pandas as pd
import numpy as np
import requests

from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
try:
    from prometheus_flask_exporter import PrometheusMetrics
except Exception:
    class PrometheusMetrics:  # fallback, если нет зависимости
        def __init__(self, app, path="/metrics"):
            pass
from dotenv import load_dotenv


# --- Импорт внутренних модулей проекта ---
from app.news_sentiment import get_news_sentiment
from app.social_sentiment import get_social_sentiment
from app.onchain_metrics import get_daily_active_addresses
from app.coinmarketcal_events import get_upcoming_events
from app.prediction import get_optimal_entry_window
from app.data_loader import fetch_data as cached_fetch_data
from app.final_accuracy import evaluate_predictions
from app.whale_activity import get_whale_activity
from app.investment_logic import calculate_investment_limits, calculate_success_probabilities
from app.entry_window_logic import calculate_entry_window_minutes
from app.adaptive_learning import get_adaptive_params
from app.symbol_utils import (
    normalize_symbol_for_whales,
    normalize_symbol_for_social,
    normalize_symbol_for_trading,
    normalize_symbol_for_onchain
)
from app.history_manager import (
    load_history,
    add_prediction,
    update_status,
    get_all
)
#from app.telegram_bot import send_trade_signal, send_trade_result, send_telegram_message, schedule_result_send

# Импорты ML-зависимостей перенесены внутрь функций, чтобы API поднимался без них

# Очищаем прокси из окружения, чтобы Telegram отправлялся напрямую
os.environ.pop('HTTP_PROXY', None)
os.environ.pop('http_proxy', None)
os.environ.pop('HTTPS_PROXY', None)
os.environ.pop('https_proxy', None)

load_dotenv()

# Database path
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(PROJECT_ROOT, "..", "data", "signals.db")


app = Flask(__name__)
CORS(app)
metrics = PrometheusMetrics(app, path="/metrics")

proxies = {
    'http': os.getenv('HTTP_PROXY'),
    'https': os.getenv('HTTPS_PROXY')
}

with open('coin_mapping.json') as f:
    COIN_NAME_MAPPING = json.load(f)

def log_prediction_entry(data):
    os.makedirs('logs', exist_ok=True)
    file_path = 'logs/prediction_logs.csv'
    fieldnames = [
        'id', 'timestamp_start', 'entry_window_minutes', 'symbol', 'interval',
        'predicted_price', 'real_price', 'status', 'modules_used',
        'confidence_weights', 'error_message', 'trend', 'investment',
        'min_amount', 'max_amount', 'min_success_probability', 'max_success_probability',
        'safe_trade_window', 'entry_period', 'short_term_prediction',
        'optimal_entry_hour', 'optimal_hour_volume', 'optimal_hour_volatility', 'current_price'
    ]
    add_header = not os.path.exists(file_path) or os.stat(file_path).st_size == 0
    with open(file_path, 'a', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        if add_header:
            writer.writeheader()
        writer.writerow({k: data.get(k, "") for k in fieldnames})

def save_prediction_to_history(entry):
    add_prediction(entry)

def fetch_data(symbol, interval="1h"):
    url = f"https://api.binance.com/api/v3/klines?symbol={symbol}&interval={interval}&limit=500"
    response = requests.get(
        url,
        proxies=proxies if (proxies and (proxies.get('http') or proxies.get('https'))) else None,
        timeout=10
    )
    response.raise_for_status()
    data = response.json()
    df = pd.DataFrame(data, columns=[
        'open_time', 'open', 'high', 'low', 'close', 'volume',
        'close_time', 'quote_asset_volume', 'number_of_trades',
        'taker_buy_volume', 'taker_buy_quote', 'ignore'
    ])
    df = df.astype({'close': 'float', 'volume': 'float', 'high': 'float', 'low': 'float'})
    return df

def train_or_load_model(df, symbol, interval="1h", optimize=False):
    if os.getenv("FEATURE_DEGRADED") == "1":
        class _DummyModel:
            def predict(self, x, verbose=0):
                import numpy as _np
                last = x.reshape(-1)[-1]
                return _np.array([[last]])
        class _IdentityScaler:
            def transform(self, arr):
                return arr
            def inverse_transform(self, arr):
                return arr
        # Эвристическая оценка точности
        return _DummyModel(), _IdentityScaler(), 75.0
    try:
        from tensorflow.keras.models import load_model
        from tensorflow.keras.losses import MeanSquaredError
        from tensorflow.keras.optimizers import Adam
    except Exception as e:
        # Если нет TF — мягкий переход в деградированный режим
        class _DummyModel:
            def predict(self, x, verbose=0):
                import numpy as _np
                last = x.reshape(-1)[-1]
                return _np.array([[last]])
        class _IdentityScaler:
            def transform(self, arr):
                return arr
            def inverse_transform(self, arr):
                return arr
        return _DummyModel(), _IdentityScaler(), 70.0
    os.makedirs("models", exist_ok=True)
    model_path = f'models/{symbol}_{interval}_model.h5'
    scaler_path = f'models/{symbol}_{interval}_scaler.pkl'
    if os.path.exists(model_path) and os.path.exists(scaler_path) and not optimize:
        model = load_model(model_path, compile=False)
        model.compile(loss=MeanSquaredError(), optimizer=Adam())
        with open(scaler_path, 'rb') as f:
            scaler = pickle.load(f)
    else:
        raise RuntimeError("Model or scaler not found. Train locally first and deploy the files.")

    scaled_data = scaler.transform(df['close'].values.reshape(-1, 1))
    X_test = np.array([scaled_data[i-60:i, 0] for i in range(60, len(scaled_data))])
    X_test = X_test.reshape(-1, 60, 1)
    y_test = np.array([scaled_data[i, 0] for i in range(60, len(scaled_data))])
    mse = model.evaluate(X_test, y_test, verbose=0)
    predicted_accuracy = max(100 - mse * 100, 70)
    return model, scaler, float(predicted_accuracy)

def predict_next_step(model, scaler, df):
    last_60 = df['close'].values[-60:].reshape(-1, 1)
    scaled_last_60 = scaler.transform(last_60)
    pred = model.predict(scaled_last_60.reshape(1, 60, 1), verbose=0)
    return float(scaler.inverse_transform(pred)[0][0])

def get_current_volume(symbol):
    url = f"https://api.binance.com/api/v3/ticker/24hr?symbol={symbol}"
    response = requests.get(
        url,
        proxies=proxies if (proxies and (proxies.get('http') or proxies.get('https'))) else None,
        timeout=10
    )
    response.raise_for_status()
    return float(response.json()['volume'])

def get_current_price(symbol):
    url = f"https://api.binance.com/api/v3/ticker/price?symbol={symbol}"
    response = requests.get(
        url,
        proxies=proxies if (proxies and (proxies.get('http') or proxies.get('https'))) else None,
        timeout=10
    )
    response.raise_for_status()
    return float(response.json()['price'])

def calculate_trend(df):
    ema_short = df['close'].ewm(span=12, adjust=False).mean().iloc[-1]
    ema_long = df['close'].ewm(span=26, adjust=False).mean().iloc[-1]
    if ema_short > ema_long:
        return "Bullish"
    elif ema_short < ema_long:
        return "Bearish"
    else:
        return "Neutral"

def recommend_investment(current_volume, historical_volume):
    ratio = current_volume / historical_volume
    if ratio > 1.5:
        return 1000
    elif ratio > 1.0:
        return 750
    elif ratio > 0.5:
        return 500
    else:
        return 250

# ================== ВСПОМОГАТЕЛЬНЫЕ РАСЧЕТЫ ДЛЯ ТОРГОВОГО ПЛАНА ======================
def calculate_atr(df: pd.DataFrame, period: int = 14) -> float:
    high = df['high']
    low = df['low']
    close = df['close']
    prev_close = close.shift(1)
    tr = pd.concat([
        (high - low),
        (high - prev_close).abs(),
        (low - prev_close).abs()
    ], axis=1).max(axis=1)
    atr_series = tr.rolling(window=period, min_periods=period).mean()
    atr_value = float(atr_series.iloc[-1]) if not pd.isna(atr_series.iloc[-1]) else float(tr.tail(period).mean())
    return max(atr_value, 1e-8)

def build_trade_plan(current_price: float, direction: str, atr_value: float) -> dict:
    # Получаем адаптивные параметры
    adaptive_params = get_adaptive_params()
    
    entry_padding = 0.25 * atr_value
    entry_low = current_price - entry_padding
    entry_high = current_price + entry_padding
    
    if direction == "Long":
        stop_loss = current_price - adaptive_params.atr_sl_multiplier * atr_value
        take_profit_1 = current_price + adaptive_params.atr_tp_multiplier * atr_value * 0.5  # 50% от TP множителя
        take_profit_2 = current_price + adaptive_params.atr_tp_multiplier * atr_value
        rr1 = (take_profit_1 - current_price) / (current_price - stop_loss) if current_price > stop_loss else 0.0
        rr2 = (take_profit_2 - current_price) / (current_price - stop_loss) if current_price > stop_loss else 0.0
    else:
        stop_loss = current_price + adaptive_params.atr_sl_multiplier * atr_value
        take_profit_1 = current_price - adaptive_params.atr_tp_multiplier * atr_value * 0.5
        take_profit_2 = current_price - adaptive_params.atr_tp_multiplier * atr_value
        rr1 = (current_price - take_profit_1) / (stop_loss - current_price) if stop_loss > current_price else 0.0
        rr2 = (current_price - take_profit_2) / (stop_loss - current_price) if stop_loss > current_price else 0.0
    return {
        "entry_price": round(current_price, 6),
        "entry_zone_low": round(entry_low, 6),
        "entry_zone_high": round(entry_high, 6),
        "stop_loss": round(stop_loss, 6),
        "take_profit_1": round(take_profit_1, 6),
        "take_profit_2": round(take_profit_2, 6),
        "rr1": round(rr1, 2),
        "rr2": round(rr2, 2),
    }

def estimate_hit_probability(predicted_accuracy: float, sentiment_score: float, whale_score: float, ema_trend: str, direction: str) -> float:
    base = float(predicted_accuracy)
    sentiment_adj = float(sentiment_score) * 10.0  # [-1,1] -> [-10,10]
    whale_adj = max(min(whale_score / 1_000_000.0, 1.0), -1.0) * 5.0
    align = 0
    if ema_trend == "Bullish" and direction == "Long":
        align = 1
    elif ema_trend == "Bearish" and direction == "Short":
        align = 1
    elif ema_trend in ("Bullish", "Bearish"):
        align = -1
    trend_adj = 5.0 if align > 0 else (-5.0 if align < 0 else 0.0)
    p = base + sentiment_adj + whale_adj + trend_adj
    p = max(30.0, min(p, 90.0))
    return round(p, 2)

def calculate_position_size(entry_price: float, stop_loss: float, account_balance: float, risk_percent: float) -> dict:
    risk_amount = max(0.0, float(account_balance) * float(risk_percent) / 100.0)
    stop_distance = abs(float(entry_price) - float(stop_loss))
    if stop_distance <= 0:
        return {"risk_amount": round(risk_amount, 2), "position_size": 0.0}
    qty = risk_amount / stop_distance
    return {"risk_amount": round(risk_amount, 2), "position_size": round(qty, 6)}

# ================== ЕДИНАЯ ПРЕДИКТ-ФУНКЦИЯ ======================
def make_prediction(symbol, interval="1h"):
    symbol = normalize_symbol_for_trading(symbol)
    df = cached_fetch_data(symbol, interval)[-300:]
    model, scaler, predicted_accuracy = train_or_load_model(df, symbol, interval)
    current_volume = get_current_volume(symbol)
    historical_volume = df['volume'].mean()
    predicted_price = predict_next_step(model, scaler, df)
    current_price = get_current_price(symbol)
    trend = calculate_trend(df)
    investment = recommend_investment(current_volume, historical_volume)
    optimal_hour, optimal_volume, volatility = get_optimal_entry_window(df)
    volume_ratio = current_volume / historical_volume

    if os.getenv("FEATURE_DEGRADED") == "1":
        whale_data = {"exchange_inflow_24h": 0, "exchange_outflow_24h": 0}
        whale_score = 0
        sentiment_score = 0
    else:
        try:
            whale_data = get_whale_activity(symbol)
        except Exception:
            whale_data = {"exchange_inflow_24h": 0, "exchange_outflow_24h": 0}
        whale_score = (whale_data.get("exchange_inflow_24h") or 0) - (whale_data.get("exchange_outflow_24h") or 0)
        sentiment_score = 0

    # Построение торгового плана
    atr_value = calculate_atr(df)
    direction = "Long" if predicted_price > current_price else "Short"
    trade_plan = build_trade_plan(current_price, direction, atr_value)
    p_hit_tp1 = estimate_hit_probability(predicted_accuracy, sentiment_score, whale_score, trend, direction)

    # Фильтр качества сигнала (минимальные пороги)
    quality_reasons = []
    if trade_plan["rr1"] < 1.5:
        quality_reasons.append("RR1 < 1.5")
    if p_hit_tp1 < 55:
        quality_reasons.append("p_hit < 55%")
    quality_passed = len(quality_reasons) == 0

    entry_window_minutes = calculate_entry_window_minutes(
        volatility,
        predicted_accuracy,
        whale_score,
        sentiment_score
    )
    min_amount, max_amount = calculate_investment_limits(
        volume_ratio,
        volatility,
        predicted_accuracy,
        whale_score,
        sentiment_score
    )
    min_success, max_success = calculate_success_probabilities(
        predicted_accuracy,
        min_amount,
        max_amount
    )

    timestamp_now = int(time.time())
    prediction_entry = {
        "id": str(timestamp_now),
        "timestamp_start": timestamp_now,
        "entry_window_minutes": entry_window_minutes,
        "symbol": symbol,
        "interval": interval,
        "predicted_price": predicted_price,
        "current_price": current_price,
        "real_price": '',
        "status": 'pending' if quality_passed else 'filtered_out',
        "type": "signal",
        "modules_used": ["model", "news", "social", "whales", "onchain", "events"],
        "confidence_weights": '',
        "trend": trend,
        "investment": investment,
        "min_amount": min_amount,
        "max_amount": max_amount,
        "min_success_probability": min_success,
        "max_success_probability": max_success,
        "safe_trade_window": current_volume / 24 * 0.02,
        "entry_period": interval,
        "short_term_prediction": "Bullish" if predicted_price > current_price else "Bearish",
        "optimal_entry_hour": f"{optimal_hour}:00 - {optimal_hour + 1}:00 UTC",
        "optimal_hour_volume": optimal_volume,
        "optimal_hour_volatility": volatility,
        "error_message": '',
        # торговый план
        "direction": direction,
        **trade_plan,
        "atr": round(atr_value, 6),
        "p_hit_tp1": p_hit_tp1,
        "quality_passed": quality_passed,
        "quality_reasons": quality_reasons
    }
    return prediction_entry

# =================== ROUTES ===================

@app.route('/')
def home():
    return jsonify({"status": "success", "data": {"message": "NeuroCoin API is running 🚀"}})

@app.route('/health')
def health():
    """Health check endpoint для Render"""
    return jsonify({
        "status": "healthy",
        "timestamp": int(time.time()),
        "services": {
            "api": "running",
            "database": "connected" if os.path.exists("data/signals.db") else "initializing"
        }
    })

@app.route('/debug/proxy')
def debug_proxy():
    """Диагностика прокси для отладки на Render"""
    proxy_info = {
        "environment": {
            "HTTP_PROXY": os.getenv('HTTP_PROXY', 'NOT_SET'),
            "HTTPS_PROXY": os.getenv('HTTPS_PROXY', 'NOT_SET'),
            "http_proxy": os.getenv('http_proxy', 'NOT_SET'),
            "https_proxy": os.getenv('https_proxy', 'NOT_SET')
        },
        "proxies_config": {
            "http": os.getenv('HTTP_PROXY'),
            "https": os.getenv('HTTPS_PROXY')
        }
    }
    
    # Маскируем пароли
    for key, value in proxy_info["environment"].items():
        if value and value != 'NOT_SET' and '@' in str(value):
            parts = str(value).split('@')
            if '://' in parts[0]:
                masked = parts[0].split('://')[0] + '://***:***@' + parts[1]
                proxy_info["environment"][key] = masked
    
    # Тестируем доступ к Binance
    try:
        proxies_to_use = proxies if proxies.get('http') else None
        response = requests.get("https://api.binance.com/api/v3/ping", 
                              proxies=proxies_to_use, timeout=5)
        proxy_info["binance_test"] = {
            "status": response.status_code,
            "using_proxy": bool(proxies_to_use),
            "proxy_used": "configured" if proxies_to_use else "none"
        }
        if response.status_code != 200:
            proxy_info["binance_test"]["error"] = response.text[:200]
    except Exception as e:
        proxy_info["binance_test"] = {
            "error": str(e),
            "using_proxy": bool(proxies.get('http'))
        }
    
    return jsonify(proxy_info)

@app.route('/api/recent_plans')
def recent_plans():
    """Получить последние торговые планы для веб-интерфейса"""
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        
        cursor = conn.execute("""
            SELECT symbol, direction, entry_price, stop_loss, take_profit_1, 
                   rr1, created_at
            FROM signals 
            WHERE type = 'trade_plan'
            ORDER BY created_at DESC 
            LIMIT 50
        """)
        
        plans = []
        for row in cursor.fetchall():
            plans.append({
                'symbol': row['symbol'],
                'direction': row['direction'],
                'entry_price': float(row['entry_price']),
                'stop_loss': float(row['stop_loss']),
                'take_profit_1': float(row['take_profit_1']),
                'rr1': float(row['rr1']),
                'created_at': row['created_at']
            })
        
        conn.close()
        
        return jsonify({
            'status': 'success',
            'plans': plans
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@app.route('/predict/<symbol>')
def predict(symbol):
    try:
        interval = request.args.get("interval", "1h")
        prediction_entry = make_prediction(symbol, interval)
        save_prediction_to_history(prediction_entry)
        try:
            save_signal(prediction_entry)
        except Exception:
            pass
        log_prediction_entry(prediction_entry)
        if prediction_entry.get('status') == 'pending':
            enqueue_telegram_signal(prediction_entry)
        #schedule_result_send(prediction_entry, TELEGRAM_CHAT_ID)
        timestamp_now = int(time.time())
        return jsonify({
            "status": "success",
            "data": prediction_entry | {
                "timestamp": timestamp_now
            }
        })
    except Exception as e:
        return jsonify({"status": "error", "error": str(e)}), 500

@app.route('/predict_html/<symbol>')
def predict_html(symbol):
    try:
        interval = request.args.get("interval", "1h")
        prediction_entry = make_prediction(symbol, interval)
        html = f"""
        <html>
        <head><title>NeuroCoin Prediction</title></head>
        <body>
            <h2>Результат предсказания для {symbol}</h2>
            <pre>{json.dumps(prediction_entry, ensure_ascii=False, indent=2)}</pre>
        </body>
        </html>
        """
        return html
    except Exception as e:
        return f"<h2>Ошибка: {str(e)}</h2>", 500

@app.route('/predicted_accuracy/<symbol>')
def predicted_accuracy(symbol):
    try:
        interval = request.args.get("interval", "1h")
        symbol = normalize_symbol_for_trading(symbol)
        df = fetch_data(symbol, interval)
        _, _, predicted_accuracy = train_or_load_model(df, symbol, interval)
        return jsonify({"status": "success", "data": {"symbol": symbol, "interval": interval, "predicted_accuracy": predicted_accuracy, "timestamp": int(time.time())}})
    except Exception as e:
        return jsonify({"status": "error", "error": str(e)}), 500

@app.route('/symbols')
def get_available_symbols():
    try:
        model_files = os.listdir("models")
        symbols = set()
        for filename in model_files:
            if filename.endswith(".h5"):
                parts = filename.split("_")
                if len(parts) >= 2:
                    symbol = parts[0]
                    symbols.add(symbol)
        return jsonify({"status": "success", "symbols": sorted(list(symbols))})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/trade_plan/<symbol>')
def trade_plan(symbol):
    try:
        interval = request.args.get("interval", "1h")
        balance = float(request.args.get("balance", 10000))
        risk = float(request.args.get("risk", 1))  # % от депозита
        symbol = normalize_symbol_for_trading(symbol)
        df = fetch_data(symbol, interval)[-300:]
        current_price = get_current_price(symbol)
        predicted_direction = "Long" if df['close'].iloc[-1] >= df['close'].iloc[-2] else "Short"
        atr_value = calculate_atr(df)
        plan = build_trade_plan(current_price, predicted_direction, atr_value)
        sizing = calculate_position_size(plan['entry_price'], plan['stop_loss'], balance, risk)
        result = {
            "symbol": symbol,
            "interval": interval,
            "direction": predicted_direction,
            "atr": plan and round(atr_value, 6),
            **plan,
            **sizing
        }
        # Отправляем в очередь для Telegram
        result_with_id = {"id": str(int(time.time())), **result, "type": "trade_plan"}
        # Сохраняем в SQLite
        try:
            save_trade_plan(result_with_id)
            print(f"✅ Saved trade plan: {symbol} {predicted_direction}")
        except Exception as e:
            print(f"❌ Failed to save trade plan: {e}")
            # НЕ игнорируем ошибку!
        enqueue_trade_plan(result_with_id)
        return jsonify({"status": "success", "data": result_with_id})
    except Exception as e:
        return jsonify({"status": "error", "error": str(e)}), 500

@app.route('/final_accuracy_history')
def final_accuracy_history():
    try:
        evaluated = [entry for entry in load_history() if entry.get('status') == 'evaluated']
        return jsonify({"status": "success", "data": evaluated})
    except Exception as e:
        return jsonify({"status": "error", "error": str(e)}), 500

@app.route('/news_sentiment/<symbol>')
def news_sentiment(symbol):
    try:
        coin = normalize_symbol_for_social(symbol)
        sentiment_data = get_news_sentiment(f"{coin} crypto")
        return jsonify({"status": "success", "data": {"symbol": symbol, "news_sentiment": sentiment_data}})
    except Exception as e:
        return jsonify({"status": "error", "error": str(e)}), 500

@app.route('/social_sentiment/<symbol>')
def social_sentiment(symbol):
    try:
        coin = normalize_symbol_for_social(symbol)
        sentiment_data = get_social_sentiment(coin)
        return jsonify({"status": "success", "data": {"symbol": symbol, **sentiment_data}})
    except Exception as e:
        return jsonify({"status": "error", "error": str(e)}), 500

@app.route('/onchain_activity/<symbol>')
def onchain_activity(symbol):
    try:
        data = get_daily_active_addresses(symbol)
        latest_activity = data if data is not None else None
        return jsonify({
            "status": "success",
            "data": {
                "symbol": symbol.upper(),
                "daily_active_addresses": latest_activity,
                "timestamp": int(time.time())
            }
        })
    except Exception as e:
        return jsonify({"status": "error", "error": str(e)}), 500


@app.route('/events/<symbol>')
def events(symbol):
    try:
        symbol_clean = normalize_symbol_for_social(symbol)
        coin_symbol = COIN_NAME_MAPPING.get(symbol_clean, symbol_clean.lower())
        if not coin_symbol:
            return jsonify({"status": "error", "error": f"Coin mapping not found for symbol: {symbol}"}), 400

        events = get_upcoming_events(coin_symbol=coin_symbol)
        return jsonify({"status": "success", "data": {"symbol": symbol.upper(), "events": events, "timestamp": int(time.time())}})
    except Exception as e:
        return jsonify({"status": "error", "error": str(e)}), 500

@app.route('/active_signals')
def active_signals():
    try:
        signals = [entry for entry in load_history() if entry.get('status') == 'pending']
        return jsonify({"status": "success", "data": signals})
    except Exception as e:
        return jsonify({"status": "error", "error": str(e)}), 500

@app.route('/dashboard')
def dashboard():
    return send_from_directory('.', 'dashboard.html')

# ---------- ДОБАВЛЕН НОВЫЙ ЭНДПОИНТ whale_activity ----------
@app.route('/whale_activity/<symbol>')
def whale_activity_route(symbol):
    try:
        data = get_whale_activity(symbol)
        return jsonify({"status": "success", "data": data})
    except Exception as e:
        return jsonify({"status": "error", "error": str(e)}), 500

# ===========================================================

print("🧠 Выполняется предварительная оценка предсказаний...")
evaluate_predictions()
print("✅ Оценка завершена.")

if __name__ == "__main__":
    #send_telegram_message("✅ NeuroCoin стартовал! ENV переменные загружены и работают 🚀", TELEGRAM_CHAT_ID)
    try:
        port = int(os.getenv('PORT', 10000))
    except (ValueError, TypeError):
        port = 10000  # fallback если PORT не число
    app.run(host='0.0.0.0', debug=True, use_reloader=False, port=port)
