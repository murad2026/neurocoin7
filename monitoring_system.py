#!/usr/bin/env python3
"""
Система мониторинга точности торговых планов NeuroCoin
Анализирует производительность, выявляет паттерны и отправляет алерты
"""
import os
import sys
import sqlite3
import pandas as pd
import json
from datetime import datetime, timedelta
from statistics import mean, stdev
from typing import Dict, List, Tuple

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from telegram_queue import enqueue_message

# Унифицированный путь к БД для всех сервисов
PROJECT_ROOT = os.path.abspath(os.path.dirname(__file__))
DB_PATH = os.path.join(PROJECT_ROOT, 'data', 'signals.db')

class PerformanceMonitor:
    def __init__(self):
        self.db_path = DB_PATH
        
    def get_performance_data(self, days: int = 30) -> pd.DataFrame:
        """Получает данные о производительности за указанный период"""
        if not os.path.exists(self.db_path):
            return pd.DataFrame()
            
        conn = sqlite3.connect(self.db_path)
        since = int((datetime.now() - timedelta(days=days)).timestamp())
        
        query = """
        SELECT s.*, o.outcome, o.r_achieved, o.outcome_time
        FROM signals s
        LEFT JOIN outcomes o ON s.id = o.signal_id
        WHERE s.type = 'trade_plan' AND s.created_at >= ?
        ORDER BY s.created_at DESC
        """
        
        df = pd.read_sql_query(query, conn, params=(since,))
        conn.close()
        return df
    
    def calculate_metrics(self, df: pd.DataFrame) -> Dict:
        """Вычисляет ключевые метрики производительности"""
        if df.empty:
            return {}
        
        total_plans = len(df)
        evaluated_df = df[df['outcome'].notna()]
        evaluated = len(evaluated_df)
        
        if evaluated == 0:
            return {
                'total_plans': total_plans,
                'evaluated': 0,
                'pending': total_plans,
                'metrics': {}
            }
        
        # Основные метрики
        wins = len(evaluated_df[evaluated_df['outcome'] == 'TP1'])
        losses = len(evaluated_df[evaluated_df['outcome'] == 'SL'])
        expired = len(evaluated_df[evaluated_df['outcome'] == 'expired'])
        
        win_rate = (wins / evaluated) * 100
        
        r_values = evaluated_df['r_achieved'].fillna(0).tolist()
        avg_r = mean(r_values) if r_values else 0
        total_r = sum(r_values)
        
        # Продвинутые метрики
        positive_r = [r for r in r_values if r > 0]
        negative_r = [r for r in r_values if r < 0]
        
        avg_win = mean(positive_r) if positive_r else 0
        avg_loss = abs(mean(negative_r)) if negative_r else 0
        
        # Expectancy = (Win Rate * Avg Win) - (Loss Rate * Avg Loss)
        loss_rate = (losses / evaluated) * 100
        expectancy = (win_rate/100 * avg_win) - (loss_rate/100 * avg_loss)
        
        # Максимальная просадка
        cumulative_r = pd.Series(r_values).cumsum()
        running_max = cumulative_r.expanding().max()
        drawdown = running_max - cumulative_r
        max_drawdown = drawdown.max()
        
        # Profit Factor = Gross Profit / Gross Loss
        gross_profit = sum(positive_r) if positive_r else 0
        gross_loss = abs(sum(negative_r)) if negative_r else 0
        profit_factor = gross_profit / gross_loss if gross_loss > 0 else float('inf')
        
        # Sharpe Ratio (упрощенный)
        sharpe_ratio = (avg_r / stdev(r_values)) if len(r_values) > 1 and stdev(r_values) > 0 else 0
        
        return {
            'total_plans': total_plans,
            'evaluated': evaluated,
            'pending': total_plans - evaluated,
            'metrics': {
                'win_rate': win_rate,
                'avg_r': avg_r,
                'total_r': total_r,
                'expectancy': expectancy,
                'max_drawdown': max_drawdown,
                'profit_factor': profit_factor,
                'sharpe_ratio': sharpe_ratio,
                'avg_win': avg_win,
                'avg_loss': avg_loss,
                'wins': wins,
                'losses': losses,
                'expired': expired
            }
        }
    
    def analyze_by_symbol(self, df: pd.DataFrame) -> Dict:
        """Анализирует производительность по символам"""
        if df.empty:
            return {}
        
        evaluated_df = df[df['outcome'].notna()]
        if evaluated_df.empty:
            return {}
        
        symbol_stats = {}
        for symbol in evaluated_df['symbol'].unique():
            symbol_df = evaluated_df[evaluated_df['symbol'] == symbol]
            r_values = symbol_df['r_achieved'].fillna(0).tolist()
            
            wins = len(symbol_df[symbol_df['outcome'] == 'TP1'])
            total = len(symbol_df)
            
            symbol_stats[symbol] = {
                'total': total,
                'wins': wins,
                'win_rate': (wins / total) * 100 if total > 0 else 0,
                'avg_r': mean(r_values) if r_values else 0,
                'total_r': sum(r_values)
            }
        
        return symbol_stats
    
    def detect_anomalies(self, df: pd.DataFrame) -> List[str]:
        """Выявляет аномалии в производительности"""
        anomalies = []
        
        if df.empty:
            return anomalies
        
        metrics = self.calculate_metrics(df)
        if not metrics.get('metrics'):
            return anomalies
        
        m = metrics['metrics']
        
        # Критические пороги
        if m['win_rate'] < 30:
            anomalies.append(f"🚨 Критически низкий винрейт: {m['win_rate']:.1f}% (норма >40%)")
        
        if m['max_drawdown'] > 5:
            anomalies.append(f"📉 Высокая просадка: {m['max_drawdown']:.2f}R (норма <3R)")
        
        if m['expectancy'] < 0:
            anomalies.append(f"⚠️ Отрицательное матожидание: {m['expectancy']:.3f} (норма >0)")
        
        if m['profit_factor'] < 1.2:
            anomalies.append(f"📊 Низкий Profit Factor: {m['profit_factor']:.2f} (норма >1.5)")
        
        # Анализ последних 10 сделок
        recent_df = df[df['outcome'].notna()].tail(10)
        if len(recent_df) >= 5:
            recent_r = recent_df['r_achieved'].fillna(0).tolist()
            recent_wins = len(recent_df[recent_df['outcome'] == 'TP1'])
            recent_wr = (recent_wins / len(recent_df)) * 100
            
            if recent_wr < 20:
                anomalies.append(f"🔥 Серия неудач: {recent_wins}/{len(recent_df)} последних сделок")
            
            if sum(recent_r) < -2:
                anomalies.append(f"📉 Просадка в последних сделках: {sum(recent_r):.2f}R")
        
        return anomalies
    
    def generate_report(self, days: int = 7) -> str:
        """Генерирует отчет о производительности"""
        df = self.get_performance_data(days)
        metrics = self.calculate_metrics(df)
        symbol_stats = self.analyze_by_symbol(df)
        anomalies = self.detect_anomalies(df)
        
        if not metrics:
            return "📊 **Performance Report**\n\nНедостаточно данных для анализа."
        
        # Основной отчет
        m = metrics.get('metrics', {})
        report = f"""📊 **Performance Report** ({days} days)

**📈 Key Metrics:**
• Total Plans: {metrics['total_plans']}
• Evaluated: {metrics['evaluated']} | Pending: {metrics['pending']}
• Win Rate: {m.get('win_rate', 0):.1f}%
• Average R: {m.get('avg_r', 0):.3f}
• Total R: {m.get('total_r', 0):.2f}
• Expectancy: {m.get('expectancy', 0):.3f}

**🎯 Advanced Metrics:**
• Max Drawdown: {m.get('max_drawdown', 0):.2f}R
• Profit Factor: {m.get('profit_factor', 0):.2f}
• Sharpe Ratio: {m.get('sharpe_ratio', 0):.2f}
• Avg Win: {m.get('avg_win', 0):.3f}R
• Avg Loss: {m.get('avg_loss', 0):.3f}R

**📊 Outcomes:**
• TP1: {m.get('wins', 0)} | SL: {m.get('losses', 0)} | Expired: {m.get('expired', 0)}"""
        
        # Статистика по символам
        if symbol_stats:
            report += "\n\n**💰 Top Performers:**\n"
            sorted_symbols = sorted(symbol_stats.items(), key=lambda x: x[1]['total_r'], reverse=True)
            for symbol, stats in sorted_symbols[:3]:
                report += f"• {symbol}: {stats['win_rate']:.1f}% WR, {stats['total_r']:.2f}R ({stats['total']} plans)\n"
        
        # Аномалии
        if anomalies:
            report += "\n\n**🚨 Alerts:**\n"
            for anomaly in anomalies:
                report += f"• {anomaly}\n"
        else:
            report += "\n\n✅ **No critical issues detected**"
        
        return report
    
    def send_alert(self, message: str):
        """Отправляет алерт в Telegram"""
        alert_entry = {
            "type": "monitoring_alert",
            "text": message,
            "timestamp": int(datetime.now().timestamp())
        }
        enqueue_message(alert_entry)
    
    def run_monitoring(self):
        """Запускает полный мониторинг"""
        print("🔍 Running performance monitoring...")
        
        # Еженедельный отчет
        weekly_report = self.generate_report(7)
        
        # Проверка аномалий за последние 3 дня
        df_recent = self.get_performance_data(3)
        anomalies = self.detect_anomalies(df_recent)
        
        if anomalies:
            alert_message = "🚨 **Performance Alert**\n\n" + "\n".join(anomalies)
            self.send_alert(alert_message)
            print(f"⚠️ Sent {len(anomalies)} alerts")
        
        # Отправляем еженедельный отчет (только по воскресеньям)
        if datetime.now().weekday() == 6:  # Воскресенье
            self.send_alert(weekly_report)
            print("📊 Sent weekly report")
        
        print("✅ Monitoring completed")

def main():
    monitor = PerformanceMonitor()
    monitor.run_monitoring()

if __name__ == "__main__":
    main()
