"""
Проверка генерации планов - мониторинг новых записей
"""
import os
import sqlite3
from datetime import datetime, timedelta

# Унифицированный путь к БД
PROJECT_ROOT = os.path.abspath(os.path.dirname(__file__))
DB_PATH = os.path.join(PROJECT_ROOT, 'data', 'signals.db')

def check_recent_generation():
    print("📈 PLAN GENERATION CHECK")
    print("=" * 50)
    print(f"Current time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    if not os.path.exists(DB_PATH):
        print("❌ Database not found!")
        return
    
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        # Всего планов
        cursor.execute("SELECT COUNT(*) FROM signals WHERE type = 'trade_plan'")
        total_plans = cursor.fetchone()[0]
        print(f"📊 Total trade plans: {total_plans}")
        
        # Планы за последние 24 часа
        yesterday = int((datetime.now() - timedelta(hours=24)).timestamp())
        cursor.execute("SELECT COUNT(*) FROM signals WHERE type = 'trade_plan' AND created_at > ?", (yesterday,))
        recent_plans = cursor.fetchone()[0]
        print(f"🕒 Plans last 24h: {recent_plans}")
        
        # Планы за последние 8 часов (один цикл)
        last_8h = int((datetime.now() - timedelta(hours=8)).timestamp())
        cursor.execute("SELECT COUNT(*) FROM signals WHERE type = 'trade_plan' AND created_at > ?", (last_8h,))
        very_recent = cursor.fetchone()[0]
        print(f"⏰ Plans last 8h: {very_recent}")
        
        # Последние 5 планов с временными метками
        cursor.execute("""
            SELECT id, created_at, symbol, direction 
            FROM signals 
            WHERE type = 'trade_plan' 
            ORDER BY created_at DESC 
            LIMIT 5
        """)
        recent = cursor.fetchall()
        
        print("\n🕒 Most recent plans:")
        for r in recent:
            dt = datetime.fromtimestamp(r[1])
            time_ago = datetime.now() - dt
            hours_ago = int(time_ago.total_seconds() / 3600)
            print(f"  {r[2]} {r[3]} | {dt.strftime('%m-%d %H:%M')} | {hours_ago}h ago")
        
        # Статус генерации
        if very_recent > 0:
            print("\n✅ Generation is ACTIVE (plans in last 8h)")
        elif recent_plans > 0:
            print("\n⚠️ Generation SLOW (no plans in last 8h, but some in 24h)")
        else:
            print("\n❌ Generation STOPPED (no plans in last 24h)")
        
        # Следующий ожидаемый запуск
        now = datetime.now()
        next_runs = []
        for hour in [8, 16, 0]:  # UTC hours
            next_run = now.replace(hour=hour, minute=0, second=0, microsecond=0)
            if next_run <= now:
                next_run += timedelta(days=1)
            next_runs.append(next_run)
        
        next_run = min(next_runs)
        local_time = next_run + timedelta(hours=3)  # UTC+3
        print(f"\n⏰ Next expected run: {local_time.strftime('%H:%M')} (in {int((next_run - now).total_seconds() / 3600)}h)")
        
        conn.close()
        
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    check_recent_generation()
