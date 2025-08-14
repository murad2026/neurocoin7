"""
Тест доступа к Binance API с текущими настройками
"""
import os
import requests
from dotenv import load_dotenv

load_dotenv()

def test_binance_access():
    print("🔍 BINANCE API ACCESS TEST")
    print("=" * 50)
    
    # Проверяем прокси настройки
    http_proxy = os.getenv('HTTP_PROXY')
    https_proxy = os.getenv('HTTPS_PROXY')
    
    print(f"HTTP_PROXY: {http_proxy or 'Not set'}")
    print(f"HTTPS_PROXY: {https_proxy or 'Not set'}")
    
    proxies = {
        'http': http_proxy,
        'https': https_proxy
    }
    
    # Убираем None значения
    proxies = {k: v for k, v in proxies.items() if v}
    
    print(f"Using proxies: {proxies if proxies else 'None'}")
    print()
    
    # Тестируем доступ к Binance API
    test_url = "https://api.binance.com/api/v3/ping"
    
    try:
        print(f"🌐 Testing: {test_url}")
        
        if proxies:
            response = requests.get(test_url, proxies=proxies, timeout=10)
        else:
            response = requests.get(test_url, timeout=10)
            
        print(f"✅ Status: {response.status_code}")
        print(f"✅ Response: {response.text}")
        
        # Тестируем получение данных
        klines_url = "https://api.binance.com/api/v3/klines"
        params = {"symbol": "BTCUSDT", "interval": "1h", "limit": 1}
        
        print(f"\n🔍 Testing klines: {klines_url}")
        
        if proxies:
            response = requests.get(klines_url, params=params, proxies=proxies, timeout=10)
        else:
            response = requests.get(klines_url, params=params, timeout=10)
            
        print(f"✅ Status: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Data received: {len(data)} klines")
        else:
            print(f"❌ Error: {response.text}")
            
    except Exception as e:
        print(f"❌ Connection failed: {e}")
        print("\n💡 Possible solutions:")
        print("1. Set FEATURE_DEGRADED=1 to work without external APIs")
        print("2. Configure working proxy servers (non-US)")
        print("3. Use alternative data sources")

if __name__ == "__main__":
    test_binance_access()
