"""
Диагностика прокси на Render
"""
import os
import requests
from dotenv import load_dotenv

load_dotenv()

def debug_proxy_config():
    print("🔍 RENDER PROXY DIAGNOSTICS")
    print("=" * 50)
    
    # Проверяем все возможные переменные прокси
    proxy_vars = [
        'HTTP_PROXY', 'HTTPS_PROXY', 
        'http_proxy', 'https_proxy',
        'ALL_PROXY', 'all_proxy'
    ]
    
    print("📋 Environment Variables:")
    for var in proxy_vars:
        value = os.getenv(var)
        if value:
            # Скрываем пароли в выводе
            if '@' in value:
                parts = value.split('@')
                masked = parts[0].split('://')[0] + '://***:***@' + parts[1]
                print(f"  {var}: {masked}")
            else:
                print(f"  {var}: {value}")
        else:
            print(f"  {var}: NOT SET")
    
    print("\n🔧 Proxy Configuration:")
    proxies = {
        'http': os.getenv('HTTP_PROXY'),
        'https': os.getenv('HTTPS_PROXY')
    }
    
    print(f"  Raw proxies dict: {proxies}")
    
    # Убираем None значения
    clean_proxies = {k: v for k, v in proxies.items() if v}
    print(f"  Clean proxies dict: {clean_proxies}")
    
    # Проверяем условие из кода
    use_proxies = proxies if proxies.get('http') else None
    print(f"  Code condition result: {use_proxies}")
    
    print("\n🌐 Testing Binance Access:")
    
    # Тест 1: без прокси
    try:
        print("  [1] Direct connection (no proxy)...")
        response = requests.get("https://api.binance.com/api/v3/ping", timeout=5)
        print(f"      Status: {response.status_code}")
        if response.status_code != 200:
            print(f"      Error: {response.text[:100]}...")
    except Exception as e:
        print(f"      Failed: {e}")
    
    # Тест 2: с прокси (если есть)
    if clean_proxies:
        try:
            print("  [2] With proxy...")
            response = requests.get("https://api.binance.com/api/v3/ping", 
                                  proxies=clean_proxies, timeout=10)
            print(f"      Status: {response.status_code}")
            if response.status_code == 200:
                print("      ✅ SUCCESS! Proxy is working!")
            else:
                print(f"      ❌ Error: {response.text[:100]}...")
        except Exception as e:
            print(f"      ❌ Failed: {e}")
    else:
        print("  [2] No proxy configured to test")
    
    # Тест 3: проверяем IP адрес через прокси
    if clean_proxies:
        try:
            print("  [3] Checking IP through proxy...")
            response = requests.get("https://httpbin.org/ip", 
                                  proxies=clean_proxies, timeout=10)
            if response.status_code == 200:
                ip_info = response.json()
                print(f"      IP: {ip_info.get('origin')}")
            else:
                print(f"      Failed to get IP")
        except Exception as e:
            print(f"      Failed: {e}")

    print("\n💡 Recommendations:")
    if not clean_proxies:
        print("  - Add HTTP_PROXY and HTTPS_PROXY environment variables on Render")
        print("  - Format: http://username:password@proxy-server:port")
    else:
        print("  - Proxy is configured, check if proxy server is accessible from Render")
        print("  - Verify proxy credentials and server status")

if __name__ == "__main__":
    debug_proxy_config()
