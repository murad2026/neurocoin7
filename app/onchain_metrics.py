import os
import json
import requests
from datetime import datetime, timedelta
from dotenv import load_dotenv
from app.symbol_utils import normalize_symbol_for_onchain

load_dotenv()

SANTIMENT_API_KEY = os.getenv('SANTIMENT_API_KEY')
URL = "https://api.santiment.net/graphql"

proxies = {
    'http': os.getenv('PROXY_HTTP'),
    'https': os.getenv('PROXY_HTTPS')
}

def query_santiment_metric(metric: str, slug: str, days: int = 30):
    """
    Запрос к Santiment API для получения данных метрики timeseriesData.

    Возвращает среднее значение по последним days дням.
    """
    to_date = datetime.utcnow()
    from_date = to_date - timedelta(days=days)

    query = f"""
    {{
      getMetric(metric: "{metric}") {{
        timeseriesData(
          selector: {{slug: "{slug}"}}
          from: "{from_date.strftime('%Y-%m-%dT%H:%M:%SZ')}"
          to: "{to_date.strftime('%Y-%m-%dT%H:%M:%SZ')}"
          interval: "1d") {{
            datetime
            value
        }}
      }}
    }}
    """

    headers = {
        'Content-Type': 'application/json',
        'Authorization': f'Apikey {SANTIMENT_API_KEY}'
    }

    try:
        response = requests.post(
            URL,
            json={'query': query},
            headers=headers,
            proxies=proxies if proxies.get('http') else None,
            timeout=10
        )
        response.raise_for_status()
        data = response.json()

        values = data.get("data", {}).get("getMetric", {}).get("timeseriesData", [])
        if not values:
            raise ValueError("Empty timeseriesData")

        numeric_values = [point["value"] for point in values if point.get("value") is not None]
        if not numeric_values:
            return 0

        avg_value = round(sum(numeric_values) / len(numeric_values), 2)
        return avg_value

    except Exception as e:
        print(f"[WARNING] Santiment metric '{metric}' error for slug '{slug}': {e}")
        return 0  # fallback на 0 при ошибке


def get_daily_active_addresses(symbol="BTCUSDT"):
    slug = normalize_symbol_for_onchain(symbol)
    return query_santiment_metric("daily_active_addresses", slug)


def get_exchange_inflow(symbol="BTCUSDT"):
    slug = normalize_symbol_for_onchain(symbol)
    return query_santiment_metric("exchange_inflow", slug)


def get_exchange_outflow(symbol="BTCUSDT"):
    slug = normalize_symbol_for_onchain(symbol)
    return query_santiment_metric("exchange_outflow", slug)


if __name__ == "__main__":
    print("📈 Daily Active Addresses (DAA):", get_daily_active_addresses("BTCUSDT"))
    print("📥 Exchange Inflow:", get_exchange_inflow("BTCUSDT"))
    print("📤 Exchange Outflow:", get_exchange_outflow("BTCUSDT"))
