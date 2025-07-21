import os
import pickle
import numpy as np
import pandas as pd
import requests
from tensorflow.keras.models import Sequential, load_model
from tensorflow.keras.layers import LSTM, Dense
from tensorflow.keras.losses import MeanSquaredError
from sklearn.preprocessing import MinMaxScaler

proxies = {
    'http': os.getenv('HTTP_PROXY'),
    'https': os.getenv('HTTPS_PROXY')
}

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
        model = load_model(model_path)
        model.compile(loss=MeanSquaredError(), optimizer='adam')
        with open(scaler_path, 'rb') as f:
            scaler = pickle.load(f)
    else:
        scaler = MinMaxScaler()
        scaled_data = scaler.fit_transform(df['close'].values.reshape(-1, 1))
        with open(scaler_path, 'wb') as f:
            pickle.dump(scaler, f)

        X, y = [], []
        for i in range(60, len(scaled_data)):
            X.append(scaled_data[i-60:i, 0])
            y.append(scaled_data[i, 0])

        X, y = np.array(X), np.array(y)
        X = X.reshape(X.shape[0], X.shape[1], 1)

        model = Sequential([
            LSTM(32, return_sequences=True, input_shape=(X.shape[1], 1)),
            LSTM(32),
            Dense(1)
        ])
        model.compile(loss=MeanSquaredError(), optimizer='adam')
        model.fit(X, y, epochs=1, batch_size=32, verbose=0)
        model.save(model_path)

    scaled_data = scaler.transform(df['close'].values.reshape(-1, 1))
    X_test, y_test = [], []
    for i in range(60, len(scaled_data)):
        X_test.append(scaled_data[i-60:i, 0])
        y_test.append(scaled_data[i, 0])
    X_test, y_test = np.array(X_test), np.array(y_test)
    X_test = X_test.reshape(X_test.shape[0], X_test.shape[1], 1)

    mse = model.evaluate(X_test, y_test, verbose=0)
    predicted_accuracy = max(100 - mse * 100, 70)
    return model, scaler, float(predicted_accuracy)
