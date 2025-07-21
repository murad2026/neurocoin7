import pandas as pd
import numpy as np
import requests

proxies = {
    'http': 'http://brd-customer-hl_79abd1a3-zone-datacenter_proxy1:lsluijlu6c29@brd.superproxy.io:33335',
    'https': 'http://brd-customer-hl_79abd1a3-zone-datacenter_proxy1:lsluijlu6c29@brd.superproxy.io:33335'
}

def fetch_data(symbol="BTCUSDT", interval="1h", limit=500):
    url = f"https://api.binance.com/api/v3/klines?symbol={symbol}&interval={interval}&limit={limit}"
    response = requests.get(url, proxies=proxies)
    data = response.json()
    df = pd.DataFrame(data, columns=[
        'open_time', 'open', 'high', 'low', 'close', 'volume',
        'close_time', 'quote_asset_volume', 'number_of_trades',
        'taker_buy_volume', 'taker_buy_quote', 'ignore'
    ])
    df['close'] = df['close'].astype(float)
    df['high'] = df['high'].astype(float)
    df['low'] = df['low'].astype(float)
    return df

# остальные функции остаются без изменений

def calculate_rsi(df, period=14):
    delta = df['close'].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()

    rs = gain / loss
    rsi = 100 - (100 / (1 + rs))
    return rsi


def calculate_macd(df):
    ema12 = df['close'].ewm(span=12, adjust=False).mean()
    ema26 = df['close'].ewm(span=26, adjust=False).mean()
    macd = ema12 - ema26
    signal = macd.ewm(span=9, adjust=False).mean()
    return macd, signal


def calculate_adx(df, period=14):
    high = df['high']
    low = df['low']
    close = df['close']

    plus_dm = high.diff()
    minus_dm = low.diff(-1)
    plus_dm[plus_dm < 0] = 0
    minus_dm[minus_dm < 0] = 0

    tr1 = pd.DataFrame(high - low)
    tr2 = pd.DataFrame(abs(high - close.shift()))
    tr3 = pd.DataFrame(abs(low - close.shift()))
    frames = [tr1, tr2, tr3]
    tr = pd.concat(frames, axis=1, join='inner').max(axis=1)

    atr = tr.rolling(window=period).mean()
    plus_di = 100 * (plus_dm.rolling(window=period).mean() / atr)
    minus_di = 100 * (minus_dm.rolling(window=period).mean() / atr)

    dx = (abs(plus_di - minus_di) / (plus_di + minus_di)) * 100
    adx = dx.rolling(window=period).mean()

    return adx


if __name__ == "__main__":
    symbol = "BTCUSDT"
    df = fetch_data(symbol)
    
    print("Total data points fetched:", len(df))

    rsi = calculate_rsi(df)
    macd, signal = calculate_macd(df)
    adx = calculate_adx(df)

    if not rsi.dropna().empty:
        print(f"RSI ({symbol}): {rsi.dropna().iloc[-1]:.2f}")
    else:
        print(f"RSI ({symbol}): Not enough data")

    if not macd.dropna().empty and not signal.dropna().empty:
        print(f"MACD ({symbol}): {macd.dropna().iloc[-1]:.4f}")
        print(f"MACD Signal ({symbol}): {signal.dropna().iloc[-1]:.4f}")
    else:
        print(f"MACD ({symbol}): Not enough data")
        print(f"MACD Signal ({symbol}): Not enough data")

    if not adx.dropna().empty:
        print(f"ADX ({symbol}): {adx.dropna().iloc[-1]:.2f}")
    else:
        print(f"ADX ({symbol}): Not enough data")
