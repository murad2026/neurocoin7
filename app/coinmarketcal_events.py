import requests
import os
from dotenv import load_dotenv

load_dotenv()

CMC_API_KEY = os.getenv("COINMARKETCAL_API_KEY")
BASE_URL = "https://developers.coinmarketcal.com/v1/events"

# Подключаем прокси из .env
proxies = {
    'http': os.getenv('PROXY_HTTP'),
    'https': os.getenv('PROXY_HTTPS')
}

def get_upcoming_events(coin_symbol="bitcoin", max_events=5):
    if not coin_symbol:
        raise ValueError("coin_symbol не может быть пустым!")

    response = requests.get(BASE_URL,
        headers={
            "x-api-key": CMC_API_KEY,
            "Accept": "application/json"
        },
        params={
            "coins": coin_symbol,
            "max": max_events
        },
        proxies=proxies
    )

    response.raise_for_status()

    data = response.json()
    events = data.get("body", [])

    if not events:
        print(f"No events found for {coin_symbol}.")
        return []

    return [{
        "title": event["title"]["en"],
        "date": event["date_event"],
        "proof": event.get("proof", "")
    } for event in events]

# Проверка
if __name__ == "__main__":
    events = get_upcoming_events(coin_symbol="bitcoin")
    print(events)
