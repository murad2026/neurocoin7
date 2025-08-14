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
        
        # Планы за последние 2 часа (новый интервал)
        last_2h = int((datetime.now() - timedelta(hours=2)).timestamp())
        cursor.execute("SELECT COUNT(*) FROM signals WHERE type = 'trade_plan' AND created_at > ?", (last_2h,))
        very_recent = cursor.fetchone()[0]
        print(f"⏰ Plans last 2h: {very_recent}")
        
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
            print("\n✅ Generation is ACTIVE (plans in last 2h)")
        elif recent_plans > 0:
            print("\n⚠️ Generation SLOW (no plans in last 2h, but some in 24h)")
        else:
            print("\n❌ Generation STOPPED (no plans in last 24h)")
        
        # Следующий ожидаемый запуск (каждый час)
        now = datetime.now()
        next_run = now.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)
        minutes_until = int((next_run - now).total_seconds() / 60)
        print(f"\n⏰ Next expected run: {next_run.strftime('%H:%M UTC')} (in {minutes_until}m)")
        
        conn.close()
        
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    check_recent_generation()
