"""
Мониторинг генерации планов в реальном времени
"""
import time
import os
import sqlite3
from datetime import datetime

# Унифицированный путь к БД
PROJECT_ROOT = os.path.abspath(os.path.dirname(__file__))
DB_PATH = os.path.join(PROJECT_ROOT, 'data', 'signals.db')

def get_latest_plan_time():
    """Получить время последнего плана"""
    if not os.path.exists(DB_PATH):
        return None
    
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("SELECT MAX(created_at) FROM signals WHERE type = 'trade_plan'")
        result = cursor.fetchone()
        conn.close()
        return result[0] if result[0] else None
    except:
        return None

def monitor_generation():
    """Мониторинг генерации в реальном времени"""
    print("🔍 GENERATION MONITOR")
    print("Checking every 30 seconds for new plans...")
    print("Press Ctrl+C to stop")
    print("=" * 50)
    
    last_plan_time = get_latest_plan_time()
    if last_plan_time:
        last_dt = datetime.fromtimestamp(last_plan_time)
        print(f"📅 Latest plan: {last_dt.strftime('%Y-%m-%d %H:%M:%S')}")
    else:
        print("📅 No plans found in database")
    
    while True:
        try:
            current_plan_time = get_latest_plan_time()
            
            if current_plan_time and current_plan_time != last_plan_time:
                new_dt = datetime.fromtimestamp(current_plan_time)
                print(f"🎉 NEW PLAN DETECTED! {new_dt.strftime('%H:%M:%S')}")
                last_plan_time = current_plan_time
            else:
                print(f"⏰ {datetime.now().strftime('%H:%M:%S')} - No new plans")
            
            time.sleep(30)
            
        except KeyboardInterrupt:
            print("\n👋 Monitoring stopped")
            break
        except Exception as e:
            print(f"❌ Error: {e}")
            time.sleep(30)

if __name__ == "__main__":
    monitor_generation()
