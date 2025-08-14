"""
Система адаптивного обучения для NeuroCoin
Анализирует результаты и корректирует параметры модели
"""
import os
import sys
import sqlite3
import pandas as pd
import numpy as np
import json
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

@dataclass
class AdaptiveParams:
    """Адаптивные параметры системы"""
    atr_sl_multiplier: float = 2.0      # Множитель ATR для Stop Loss
    atr_tp_multiplier: float = 4.0      # Множитель ATR для Take Profit
    min_rr_threshold: float = 1.2       # Минимальный RR для качественных планов
    confidence_threshold: float = 0.6   # Минимальная уверенность модели
    volume_multiplier: float = 1.5      # Множитель среднего объема
    
    def to_dict(self) -> dict:
        return {
            'atr_sl_multiplier': self.atr_sl_multiplier,
            'atr_tp_multiplier': self.atr_tp_multiplier,
            'min_rr_threshold': self.min_rr_threshold,
            'confidence_threshold': self.confidence_threshold,
            'volume_multiplier': self.volume_multiplier,
            'updated_at': datetime.now().isoformat()
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> 'AdaptiveParams':
        return cls(
            atr_sl_multiplier=data.get('atr_sl_multiplier', 2.0),
            atr_tp_multiplier=data.get('atr_tp_multiplier', 4.0),
            min_rr_threshold=data.get('min_rr_threshold', 1.2),
            confidence_threshold=data.get('confidence_threshold', 0.6),
            volume_multiplier=data.get('volume_multiplier', 1.5)
        )

class AdaptiveLearningSystem:
    def __init__(self):
        self.db_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'signals.db')
        self.params_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'adaptive_params.json')
        self.params = self.load_params()
        
    def load_params(self) -> AdaptiveParams:
        """Загружает адаптивные параметры"""
        if os.path.exists(self.params_path):
            try:
                with open(self.params_path, 'r') as f:
                    data = json.load(f)
                return AdaptiveParams.from_dict(data)
            except Exception as e:
                print(f"Ошибка загрузки параметров: {e}")
        
        return AdaptiveParams()  # Значения по умолчанию
    
    def save_params(self):
        """Сохраняет адаптивные параметры"""
        os.makedirs(os.path.dirname(self.params_path), exist_ok=True)
        with open(self.params_path, 'w') as f:
            json.dump(self.params.to_dict(), f, indent=2)
    
    def get_performance_data(self, days: int = 14) -> pd.DataFrame:
        """Получает данные о производительности за период"""
        if not os.path.exists(self.db_path):
            return pd.DataFrame()
            
        conn = sqlite3.connect(self.db_path)
        since = int((datetime.now() - timedelta(days=days)).timestamp())
        
        query = """
        SELECT s.*, o.outcome, o.r_achieved, o.outcome_time
        FROM signals s
        LEFT JOIN outcomes o ON s.id = o.signal_id
        WHERE s.type = 'trade_plan' 
        AND s.created_at >= ?
        AND o.outcome IS NOT NULL
        ORDER BY s.created_at DESC
        """
        
        df = pd.read_sql_query(query, conn, params=(since,))
        conn.close()
        return df
    
    def analyze_sl_performance(self, df: pd.DataFrame) -> float:
        """Анализирует эффективность Stop Loss"""
        if df.empty:
            return self.params.atr_sl_multiplier
        
        sl_hits = df[df['outcome'] == 'SL']
        if len(sl_hits) < 5:  # Недостаточно данных
            return self.params.atr_sl_multiplier
        
        # Если слишком много SL срабатываний (>70%), увеличиваем множитель
        sl_rate = len(sl_hits) / len(df)
        
        if sl_rate > 0.7:
            new_multiplier = min(self.params.atr_sl_multiplier * 1.1, 3.0)
            print(f"📉 Высокий SL rate ({sl_rate:.1%}), увеличиваем SL множитель: {self.params.atr_sl_multiplier:.2f} → {new_multiplier:.2f}")
            return new_multiplier
        elif sl_rate < 0.3:
            new_multiplier = max(self.params.atr_sl_multiplier * 0.95, 1.5)
            print(f"📈 Низкий SL rate ({sl_rate:.1%}), уменьшаем SL множитель: {self.params.atr_sl_multiplier:.2f} → {new_multiplier:.2f}")
            return new_multiplier
        
        return self.params.atr_sl_multiplier
    
    def analyze_tp_performance(self, df: pd.DataFrame) -> float:
        """Анализирует эффективность Take Profit"""
        if df.empty:
            return self.params.atr_tp_multiplier
        
        tp_hits = df[df['outcome'] == 'TP1']
        if len(tp_hits) < 5:
            return self.params.atr_tp_multiplier
        
        # Если слишком мало TP срабатываний (<30%), уменьшаем множитель
        tp_rate = len(tp_hits) / len(df)
        
        if tp_rate < 0.3:
            new_multiplier = max(self.params.atr_tp_multiplier * 0.9, 2.5)
            print(f"📉 Низкий TP rate ({tp_rate:.1%}), уменьшаем TP множитель: {self.params.atr_tp_multiplier:.2f} → {new_multiplier:.2f}")
            return new_multiplier
        elif tp_rate > 0.6:
            new_multiplier = min(self.params.atr_tp_multiplier * 1.05, 6.0)
            print(f"📈 Высокий TP rate ({tp_rate:.1%}), увеличиваем TP множитель: {self.params.atr_tp_multiplier:.2f} → {new_multiplier:.2f}")
            return new_multiplier
        
        return self.params.atr_tp_multiplier
    
    def analyze_rr_threshold(self, df: pd.DataFrame) -> float:
        """Анализирует оптимальный порог RR"""
        if df.empty:
            return self.params.min_rr_threshold
        
        # Группируем по RR и смотрим производительность
        df['rr_bucket'] = pd.cut(df['rr1'], bins=[0, 1.5, 2.0, 2.5, 3.0, float('inf')], labels=['<1.5', '1.5-2.0', '2.0-2.5', '2.5-3.0', '>3.0'])
        
        performance_by_rr = df.groupby('rr_bucket').agg({
            'outcome': lambda x: (x == 'TP1').sum() / len(x) if len(x) > 0 else 0,
            'r_achieved': 'mean'
        }).round(3)
        
        # Ищем оптимальный порог (лучшая комбинация винрейта и R)
        best_threshold = self.params.min_rr_threshold
        best_score = 0
        
        for rr_range, stats in performance_by_rr.iterrows():
            if pd.isna(stats['outcome']) or pd.isna(stats['r_achieved']):
                continue
            
            # Комбинированный скор: винрейт * средний R
            score = stats['outcome'] * stats['r_achieved']
            
            if score > best_score and stats['outcome'] > 0.4:  # Минимум 40% винрейт
                if rr_range == '1.5-2.0':
                    best_threshold = 1.7
                elif rr_range == '2.0-2.5':
                    best_threshold = 2.0
                elif rr_range == '2.5-3.0':
                    best_threshold = 2.3
                elif rr_range == '>3.0':
                    best_threshold = 2.5
                best_score = score
        
        if best_threshold != self.params.min_rr_threshold:
            print(f"🎯 Оптимизация RR порога: {self.params.min_rr_threshold:.2f} → {best_threshold:.2f}")
        
        return best_threshold
    
    def analyze_symbol_performance(self, df: pd.DataFrame) -> List[str]:
        """Анализирует производительность по символам и возвращает blacklist"""
        if df.empty:
            return []
        
        blacklist = []
        symbol_stats = df.groupby('symbol').agg({
            'outcome': [
                lambda x: len(x),  # total
                lambda x: (x == 'TP1').sum(),  # wins
                lambda x: (x == 'TP1').sum() / len(x) if len(x) > 0 else 0  # win_rate
            ],
            'r_achieved': 'mean'
        }).round(3)
        
        symbol_stats.columns = ['total', 'wins', 'win_rate', 'avg_r']
        
        # Исключаем символы с плохой производительностью
        for symbol, stats in symbol_stats.iterrows():
            if stats['total'] >= 5:  # Минимум 5 сделок для анализа
                if stats['win_rate'] < 0.25 or stats['avg_r'] < -0.5:
                    blacklist.append(symbol)
                    print(f"❌ Добавляем {symbol} в blacklist: WR={stats['win_rate']:.1%}, Avg R={stats['avg_r']:.3f}")
        
        return blacklist
    
    def run_adaptive_learning(self) -> Dict:
        """Запускает процесс адаптивного обучения"""
        print("🧠 Running adaptive learning system...")
        
        # Получаем данные за последние 2 недели
        df = self.get_performance_data(14)
        
        if df.empty or len(df) < 10:
            print("⚠️ Недостаточно данных для адаптивного обучения")
            return {'status': 'insufficient_data'}
        
        print(f"📊 Анализируем {len(df)} торговых планов...")
        
        # Сохраняем старые параметры
        old_params = self.params.to_dict()
        
        # Анализируем и обновляем параметры
        new_sl_mult = self.analyze_sl_performance(df)
        new_tp_mult = self.analyze_tp_performance(df)
        new_rr_threshold = self.analyze_rr_threshold(df)
        symbol_blacklist = self.analyze_symbol_performance(df)
        
        # Обновляем параметры
        self.params.atr_sl_multiplier = new_sl_mult
        self.params.atr_tp_multiplier = new_tp_mult
        self.params.min_rr_threshold = new_rr_threshold
        
        # Сохраняем обновленные параметры
        self.save_params()
        
        # Сохраняем blacklist
        blacklist_path = os.path.join(os.path.dirname(self.params_path), 'symbol_blacklist.json')
        with open(blacklist_path, 'w') as f:
            json.dump({
                'symbols': symbol_blacklist,
                'updated_at': datetime.now().isoformat(),
                'reason': 'poor_performance'
            }, f, indent=2)
        
        # Формируем отчет об изменениях
        changes = []
        if abs(old_params['atr_sl_multiplier'] - new_sl_mult) > 0.05:
            changes.append(f"SL Multiplier: {old_params['atr_sl_multiplier']:.2f} → {new_sl_mult:.2f}")
        
        if abs(old_params['atr_tp_multiplier'] - new_tp_mult) > 0.05:
            changes.append(f"TP Multiplier: {old_params['atr_tp_multiplier']:.2f} → {new_tp_mult:.2f}")
        
        if abs(old_params['min_rr_threshold'] - new_rr_threshold) > 0.05:
            changes.append(f"RR Threshold: {old_params['min_rr_threshold']:.2f} → {new_rr_threshold:.2f}")
        
        if symbol_blacklist:
            changes.append(f"Blacklisted symbols: {', '.join(symbol_blacklist)}")
        
        result = {
            'status': 'completed',
            'analyzed_plans': len(df),
            'changes_made': len(changes),
            'changes': changes,
            'new_params': self.params.to_dict(),
            'blacklisted_symbols': symbol_blacklist
        }
        
        if changes:
            print(f"✅ Система адаптировалась! Внесено {len(changes)} изменений:")
            for change in changes:
                print(f"  • {change}")
            
            # Отправляем уведомление в Telegram
            from telegram_queue import enqueue_message
            alert_message = f"🧠 **Adaptive Learning Update**\n\nСистема адаптировалась на основе {len(df)} торговых планов:\n\n" + "\n".join([f"• {change}" for change in changes])
            
            alert_entry = {
                "type": "adaptive_learning",
                "text": alert_message,
                "timestamp": int(datetime.now().timestamp())
            }
            enqueue_message(alert_entry)
        else:
            print("✅ Параметры оптимальны, изменений не требуется")
        
        return result

def get_adaptive_params() -> AdaptiveParams:
    """Публичная функция для получения текущих адаптивных параметров"""
    system = AdaptiveLearningSystem()
    return system.params

def main():
    """Запуск адаптивного обучения"""
    system = AdaptiveLearningSystem()
    result = system.run_adaptive_learning()
    
    # Выводим результат
    print("\n" + "="*50)
    print("🧠 ADAPTIVE LEARNING REPORT")
    print("="*50)
    print(json.dumps(result, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
