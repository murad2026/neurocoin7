import requests
import os
from dotenv import load_dotenv
from app.symbol_utils import normalize_symbol_for_onchain  # ✅ Добавлено

load_dotenv()

SANTIMENT_API_KEY = os.getenv('SANTIMENT_API_KEY')
SANTIMENT_URL = "https://api.santiment.net/graphql"

proxies = {
    'http': os.getenv('PROXY_HTTP'),
    'https': os.getenv('PROXY_HTTPS')
}

def get_whale_activity(symbol="BTCUSDT"):
    # Фича-флаг: по умолчанию отключено
    if os.getenv("FEATURE_USE_SANTIMENT", "0") != "1":
        return {"exchange_inflow_24h": 0, "exchange_outflow_24h": 0}
    slug = normalize_symbol_for_onchain(symbol)

    from datetime import datetime, timedelta
    to_dt = datetime.utcnow()
    from_dt = to_dt - timedelta(days=1)
    from_date = from_dt.strftime('%Y-%m-%dT%H:%M:%SZ')
    to_date = to_dt.strftime('%Y-%m-%dT%H:%M:%SZ')

    query = f"""
    {{
      exchangeInflow: getMetric(metric: "exchange_inflow") {{
        timeseriesData(
          selector: {{slug: "{slug}"}}
          from: "{from_date}"
          to: "{to_date}"
          interval: "1d"
        ) {{
          datetime
          value
        }}
      }}
      exchangeOutflow: getMetric(metric: "exchange_outflow") {{
        timeseriesData(
          selector: {{slug: "{slug}"}}
          from: "{from_date}"
          to: "{to_date}"
          interval: "1d"
        ) {{
          datetime
          value
        }}
      }}
    }}
    """

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Apikey {SANTIMENT_API_KEY}"
    }

    try:
        response = requests.post(
        SANTIMENT_URL,
        json={'query': query},
        headers=headers,
        proxies=proxies if proxies.get('http') else None,
        timeout=10
    )
        response.raise_for_status()
        data = response.json()
        if 'errors' in data:
            # Возвращаем нули, не падаем
            return {"exchange_inflow_24h": 0, "exchange_outflow_24h": 0}
        inflow_data = data['data']['exchangeInflow']['timeseriesData']
        outflow_data = data['data']['exchangeOutflow']['timeseriesData']
        inflow_value = inflow_data[0]['value'] if inflow_data else 0
        outflow_value = outflow_data[0]['value'] if outflow_data else 0
        return {
            "exchange_inflow_24h": inflow_value,
            "exchange_outflow_24h": outflow_value,
        }
    except Exception:
        # Любая ошибка — безопасные дефолты
        return {"exchange_inflow_24h": 0, "exchange_outflow_24h": 0}

# Пример ручного запуска
if __name__ == "__main__":
    print(get_whale_activity("BTCUSDT"))
