"""
Диагностика базы данных - проверяем данные в signals.db
"""
import os
import sqlite3
from datetime import datetime

# Унифицированный путь к БД
PROJECT_ROOT = os.path.abspath(os.path.dirname(__file__))
DB_PATH = os.path.join(PROJECT_ROOT, 'data', 'signals.db')

def debug_database():
    print("🔍 DATABASE DIAGNOSTIC")
    print("=" * 50)
    print(f"DB Path: {DB_PATH}")
    print(f"DB Exists: {os.path.exists(DB_PATH)}")
    
    if not os.path.exists(DB_PATH):
        print("❌ Database file not found!")
        return
    
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        # Проверяем таблицы
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = cursor.fetchall()
        print(f"📋 Tables: {[t[0] for t in tables]}")
        
        # Проверяем signals
        cursor.execute("SELECT COUNT(*) FROM signals")
        signals_count = cursor.fetchone()[0]
        print(f"📊 Total signals: {signals_count}")
        
        if signals_count > 0:
            # Последние 5 записей
            cursor.execute("SELECT id, created_at, symbol, type FROM signals ORDER BY created_at DESC LIMIT 5")
            recent = cursor.fetchall()
            print("\n🕒 Recent signals:")
            for r in recent:
                dt = datetime.fromtimestamp(r[1]).strftime('%Y-%m-%d %H:%M:%S')
                print(f"  {r[0][:8]}... | {dt} | {r[2]} | {r[3]}")
        
        # Проверяем outcomes
        cursor.execute("SELECT COUNT(*) FROM outcomes")
        outcomes_count = cursor.fetchone()[0]
        print(f"📈 Total outcomes: {outcomes_count}")
        
        if outcomes_count > 0:
            cursor.execute("SELECT outcome, COUNT(*) FROM outcomes GROUP BY outcome")
            outcome_stats = cursor.fetchall()
            print("📊 Outcome breakdown:")
            for outcome, count in outcome_stats:
                print(f"  {outcome}: {count}")
        
        conn.close()
        
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    debug_database()
