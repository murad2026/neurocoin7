# data_loader.py

import pandas as pd
import requests
import os
from dotenv import load_dotenv

load_dotenv()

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
