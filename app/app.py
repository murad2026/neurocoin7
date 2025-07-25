import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from telegram_queue import enqueue_telegram_signal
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
from tensorflow.keras.models import load_model
from flask_cors import CORS
from prometheus_flask_exporter import PrometheusMetrics
from dotenv import load_dotenv


# --- Импорт внутренних модулей проекта ---
from app.news_sentiment import get_news_sentiment
from app.social_sentiment import get_social_sentiment
from app.onchain_metrics import get_daily_active_addresses
from app.coinmarketcal_events import get_upcoming_events
from app.prediction import get_optimal_entry_window
from app.final_accuracy import evaluate_predictions
from app.whale_activity import get_whale_activity
from app.investment_logic import calculate_investment_limits, calculate_success_probabilities
from app.entry_window_logic import calculate_entry_window_minutes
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

from tensorflow.keras.models import load_model
from tensorflow.keras.losses import MeanSquaredError
from tensorflow.keras.optimizers import Adam
from sklearn.preprocessing import MinMaxScaler

# Очищаем прокси из окружения, чтобы Telegram отправлялся напрямую
os.environ.pop('HTTP_PROXY', None)
os.environ.pop('http_proxy', None)
os.environ.pop('HTTPS_PROXY', None)
os.environ.pop('https_proxy', None)

load_dotenv()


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
    response = requests.get(url, proxies=proxies)
    response.raise_for_status()
    data = response.json()
    df = pd.DataFrame(data, columns=[
        'open_time', 'open', 'high', 'low', 'close', 'volume',
        'close_time', 'quote_asset_volume', 'number_of_trades',
        'taker_buy_volume', 'taker_buy_quote', 'ignore'
    ])
    df = df.astype({'close': 'float', 'volume': 'float'})
    return df

def train_or_load_model(df, symbol, interval="1h", optimize=False):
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
    response = requests.get(url, proxies=proxies)
    response.raise_for_status()
    return float(response.json()['volume'])

def get_current_price(symbol):
    url = f"https://api.binance.com/api/v3/ticker/price?symbol={symbol}"
    response = requests.get(url, proxies=proxies)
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

# ================== ЕДИНАЯ ПРЕДИКТ-ФУНКЦИЯ ======================
def make_prediction(symbol, interval="1h"):
    symbol = normalize_symbol_for_trading(symbol)
    df = fetch_data(symbol, interval)[-300:]
    model, scaler, predicted_accuracy = train_or_load_model(df, symbol, interval)
    current_volume = get_current_volume(symbol)
    historical_volume = df['volume'].mean()
    predicted_price = predict_next_step(model, scaler, df)
    current_price = get_current_price(symbol)
    trend = calculate_trend(df)
    investment = recommend_investment(current_volume, historical_volume)
    optimal_hour, optimal_volume, volatility = get_optimal_entry_window(df)
    volume_ratio = current_volume / historical_volume

    whale_data = get_whale_activity(symbol)
    whale_score = (whale_data.get("exchange_inflow_24h") or 0) - (whale_data.get("exchange_outflow_24h") or 0)
    sentiment_data = get_news_sentiment(symbol)
    sentiment_score = sentiment_data.get("sentiment", 0)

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
        "status": 'pending',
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
        "error_message": ''
    }
    return prediction_entry

# =================== ROUTES ===================

@app.route('/')
def home():
    return jsonify({"status": "success", "data": {"message": "NeuroCoin API is running 🚀"}})

@app.route('/predict/<symbol>')
def predict(symbol):
    try:
        interval = request.args.get("interval", "1h")
        prediction_entry = make_prediction(symbol, interval)
        save_prediction_to_history(prediction_entry)
        log_prediction_entry(prediction_entry)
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
    app.run(debug=True, use_reloader=False, port=10000)
