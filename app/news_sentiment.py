import requests
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
import os
from dotenv import load_dotenv

load_dotenv()

NEWS_API_KEY = os.getenv('NEWS_API_KEY')

# Подключаем прокси из .env
proxies = {
    'http': os.getenv('PROXY_HTTP'),
    'https': os.getenv('PROXY_HTTPS')
}

def get_news_sentiment(query, language='en', page_size=10):
    url = f'https://newsapi.org/v2/everything?q={query}&language={language}&pageSize={page_size}&apiKey={NEWS_API_KEY}'
    response = requests.get(
        url,
        proxies=proxies if proxies.get('http') else None,
        timeout=10
    )
    response.raise_for_status()
    news_data = response.json()

    analyzer = SentimentIntensityAnalyzer()
    sentiments = []

    for article in news_data.get('articles', []):
        title = article.get('title', '')
        sentiment_score = analyzer.polarity_scores(title)['compound']
        sentiments.append(sentiment_score)

    avg_sentiment = sum(sentiments) / len(sentiments) if sentiments else 0
    sentiment_label = (
        "Positive" if avg_sentiment > 0
        else "Negative" if avg_sentiment < 0
        else "Neutral"
    )

    return {
        "average_sentiment_score": round(avg_sentiment, 2),
        "sentiment_label": sentiment_label
    }

# тест
if __name__ == "__main__":
    sentiment = get_news_sentiment("bitcoin")
    print(sentiment)
