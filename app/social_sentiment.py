import requests
import os
import json
from dotenv import load_dotenv

load_dotenv()

LUNARCRUSH_API_KEY = os.getenv('LUNARCRUSH_API_KEY')

# Подключаем прокси из .env
proxies = {
    'http': os.getenv('PROXY_HTTP'),
    'https': os.getenv('PROXY_HTTPS')
}

def get_social_sentiment(symbol):
    url = "https://lunarcrush.com/api4/public/coins/list/v1"
    headers = {
        'Authorization': f'Bearer {LUNARCRUSH_API_KEY}'
    }

    response = requests.get(
        url,
        headers=headers,
        proxies=proxies if proxies.get('http') else None,
        timeout=10
    )
    response.raise_for_status()

    data = response.json()

    for coin in data.get('data', []):
        if coin.get('symbol') == symbol.upper():
            sentiment_score = coin.get('sentiment')
            social_mentions = coin.get('social_volume_24h')
            bullish_sentiment = coin.get('galaxy_score')

            sentiment_label = 'Neutral'
            if sentiment_score is not None:
                if sentiment_score > 60:
                    sentiment_label = 'Positive'
                elif sentiment_score < 40:
                    sentiment_label = 'Negative'

            return {
                'social_sentiment_score': sentiment_score,
                'social_sentiment_label': sentiment_label,
                'social_mentions': social_mentions,
                'bullish_sentiment': bullish_sentiment
            }

    raise Exception("Coin not found or Sentiment data not available")

if __name__ == "__main__":
    bitcoin_sentiment = get_social_sentiment('BTC')
    print(bitcoin_sentiment)
