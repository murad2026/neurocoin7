# data_loader.py

import os
import time
from typing import Tuple
import pandas as pd
import requests
from dotenv import load_dotenv

load_dotenv()

proxies = {
    'http': os.getenv('HTTP_PROXY'),
    'https': os.getenv('HTTPS_PROXY')
}

DATA_DIR = os.path.join(os.getcwd(), 'data', 'klines')
os.makedirs(DATA_DIR, exist_ok=True)

def _cache_path(symbol: str, interval: str) -> str:
    return os.path.join(DATA_DIR, f"{symbol}_{interval}.parquet")

def _load_cache(symbol: str, interval: str) -> Tuple[pd.DataFrame, int]:
    path = _cache_path(symbol, interval)
    if not os.path.exists(path):
        return pd.DataFrame(), 0
    df = pd.read_parquet(path)
    last_close_time = int(df['close_time'].max()) if not df.empty else 0
    return df, last_close_time

def _save_cache(symbol: str, interval: str, df: pd.DataFrame) -> None:
    path = _cache_path(symbol, interval)
    df.to_parquet(path, index=False)

def fetch_data(symbol, interval="1h"):
    # Try cache first
    cached_df, last_close = _load_cache(symbol, interval)

    # If cached data newer than 10 minutes for 1h TF, reuse
    now_ms = int(time.time() * 1000)
    freshness_ms = 10 * 60 * 1000 if interval == '1h' else 60 * 1000
    if not cached_df.empty and (now_ms - last_close) < freshness_ms:
        return cached_df

    # Fetch latest window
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

    # Merge with cache
    if not cached_df.empty:
        merged = pd.concat([cached_df, df], ignore_index=True)
        merged = merged.drop_duplicates(subset=['open_time'], keep='last').sort_values('open_time')
        _save_cache(symbol, interval, merged)
        return merged
    _save_cache(symbol, interval, df)
    return df
