#!/usr/bin/env python3
"""
Скрипт для генерации и отправки ежедневных отчетов.
Запускается автоматически каждый день.
"""
import sys
import os
import json
from datetime import datetime

# Добавляем корневую директорию в путь
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.report import generate_daily_report
from telegram_queue import enqueue_message


def format_daily_report(report_data: dict) -> str:
    """Форматирует отчет для отправки в Telegram"""
    summary = report_data["summary"]
    
    # Emoji для статуса
    if summary["win_rate_tp1_percent"] >= 60:
        status_emoji = "🔥"
    elif summary["win_rate_tp1_percent"] >= 40:
        status_emoji = "📈"
    else:
        status_emoji = "⚠️"
    
    # Форматируем дату
    date_str = datetime.utcfromtimestamp(report_data["until"]).strftime("%Y-%m-%d")
    
    return f"""📊 **Daily Report** {date_str} {status_emoji}

**Summary:**
• Total Plans: {summary["total"]}
• Evaluated: {summary["evaluated"]}
• Pending: {summary["pending"]}

**Performance:**
• Win Rate: {summary["win_rate_tp1_percent"]}%
• Avg R-multiple: {summary["avg_r"]}
• TP1: {summary["outcomes"]["TP1"]} | SL: {summary["outcomes"]["SL"]} | Expired: {summary["outcomes"]["expired"]}

**Status:** {"🟢 Good" if summary["win_rate_tp1_percent"] >= 50 else "🟡 Moderate" if summary["win_rate_tp1_percent"] >= 30 else "🔴 Needs Improvement"}
"""


def main():
    print("📊 Generating daily report...")
    
    try:
        # Генерируем отчет
        report_path = generate_daily_report(days=1)
        print(f"✅ Report saved to: {report_path}")
        
        # Читаем отчет
        with open(report_path, 'r') as f:
            report_data = json.load(f)
        
        # Форматируем для Telegram
        message_text = format_daily_report(report_data)
        
        # Отправляем в очередь Telegram
        message_entry = {
            "type": "daily_report",
            "text": message_text,
            "timestamp": int(datetime.now().timestamp())
        }
        
        enqueue_message(message_entry)
        print("📱 Report queued for Telegram")
        
        return 0
        
    except Exception as e:
        print(f"❌ Error generating daily report: {e}")
        return 1


if __name__ == "__main__":
    exit(main())
