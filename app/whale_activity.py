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
    slug = normalize_symbol_for_onchain(symbol)  # ✅ исправлено

    from_date = "2025-03-28T00:00:00Z"
    to_date = "2025-03-29T00:00:00Z"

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

    response = requests.post(SANTIMENT_URL, json={'query': query}, headers=headers, proxies=proxies)
    response.raise_for_status()

    data = response.json()

    if 'errors' in data:
        raise Exception(f"Invalid API response: {data}")

    inflow_data = data['data']['exchangeInflow']['timeseriesData']
    outflow_data = data['data']['exchangeOutflow']['timeseriesData']

    inflow_value = inflow_data[0]['value'] if inflow_data else None
    outflow_value = outflow_data[0]['value'] if outflow_data else None

    return {
        "exchange_inflow_24h": inflow_value,
        "exchange_outflow_24h": outflow_value,
    }

# Пример ручного запуска
if __name__ == "__main__":
    print(get_whale_activity("BTCUSDT"))
