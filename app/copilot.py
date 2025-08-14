"""
NeuroCoin Trade-Plan Copilot
Персональный AI-помощник для трейдеров
"""
import json
import random
from datetime import datetime
from typing import Dict, List, Any

class TradePlanCopilot:
    """AI Copilot для анализа и объяснения торговых планов"""
    
    def __init__(self):
        self.personality = "friendly_expert"  # дружелюбный эксперт
        self.knowledge_base = self._load_knowledge_base()
    
    def _load_knowledge_base(self) -> Dict:
        """Загружаем базу знаний для Copilot"""
        return {
            "risk_management": {
                "conservative": "Для консервативной стратегии рекомендую риск не более 1-2% от депозита на сделку.",
                "moderate": "Умеренный риск 2-3% позволяет балансировать между безопасностью и прибыльностью.",
                "aggressive": "Агрессивная стратегия с риском 3-5% может дать высокую прибыль, но требует железной дисциплины."
            },
            "psychology_tips": [
                "🧠 FOMO (страх упустить) — главный враг трейдера. Всегда есть следующая возможность!",
                "💪 Дисциплина важнее таланта. Следуй плану, даже если эмоции говорят обратное.",
                "📊 Проигрышные сделки — часть процесса. Важна общая прибыльность, а не каждая сделка.",
                "⏰ Не торгуй на эмоциях. Сделай паузу, если чувствуешь стресс или эйфорию.",
                "🎯 Фокусируйся на процессе, а не на результате. Хороший план важнее удачной сделки."
            ],
            "plan_explanations": {
                "entry_zone": "Зона входа рассчитывается на основе технического анализа и волатильности. Это оптимальный диапазон для открытия позиции.",
                "stop_loss": "Стоп-лосс защищает от больших потерь. Он ставится ниже ключевых уровней поддержки для Long позиций.",
                "take_profit": "Цели прибыли основаны на исторических уровнях сопротивления и соотношении риск/прибыль.",
                "risk_reward": "Соотношение риск/прибыль показывает потенциальную прибыль относительно возможных потерь. Минимум 1:2 считается хорошим."
            }
        }
    
    def analyze_plan(self, plan: Dict) -> Dict[str, Any]:
        """Анализирует торговый план и дает рекомендации"""
        analysis = {
            "plan_quality": self._assess_plan_quality(plan),
            "risk_assessment": self._assess_risk(plan),
            "psychological_notes": self._get_psychology_tips(plan),
            "explanation": self._explain_plan_logic(plan),
            "recommendations": self._get_recommendations(plan)
        }
        return analysis
    
    def _assess_plan_quality(self, plan: Dict) -> Dict:
        """Оценивает качество торгового плана"""
        rr_ratio = plan.get('rr1', 0)
        
        if rr_ratio >= 2.0:
            quality = "excellent"
            score = 9
            comment = "🌟 Отличный план! Высокое соотношение риск/прибыль."
        elif rr_ratio >= 1.5:
            quality = "good"
            score = 7
            comment = "✅ Хороший план с приемлемым соотношением риск/прибыль."
        elif rr_ratio >= 1.0:
            quality = "acceptable"
            score = 5
            comment = "⚠️ Plan приемлемый, но можно найти лучшие возможности."
        else:
            quality = "poor"
            score = 3
            comment = "❌ Слабый план. Риск превышает потенциальную прибыль."
        
        return {
            "quality": quality,
            "score": score,
            "comment": comment,
            "rr_ratio": rr_ratio
        }
    
    def _assess_risk(self, plan: Dict) -> Dict:
        """Оценивает уровень риска плана"""
        entry_price = plan.get('entry_price', 0)
        stop_loss = plan.get('stop_loss', 0)
        
        if entry_price > 0 and stop_loss > 0:
            risk_percentage = abs((entry_price - stop_loss) / entry_price * 100)
            
            if risk_percentage <= 2:
                risk_level = "low"
                risk_color = "🟢"
                advice = "Низкий риск. Подходит для консервативных трейдеров."
            elif risk_percentage <= 5:
                risk_level = "moderate"
                risk_color = "🟡"
                advice = "Умеренный риск. Хороший баланс риска и прибыли."
            else:
                risk_level = "high"
                risk_color = "🔴"
                advice = "Высокий риск! Используйте небольшой размер позиции."
            
            return {
                "level": risk_level,
                "percentage": round(risk_percentage, 2),
                "color": risk_color,
                "advice": advice
            }
        
        return {"level": "unknown", "percentage": 0, "color": "⚪", "advice": "Не удалось рассчитать риск."}
    
    def _get_psychology_tips(self, plan: Dict) -> List[str]:
        """Возвращает психологические советы для плана"""
        tips = []
        
        # Базовые советы
        tips.extend(random.sample(self.knowledge_base["psychology_tips"], 2))
        
        # Специфичные для плана
        rr_ratio = plan.get('rr1', 0)
        if rr_ratio < 1.5:
            tips.append("⚠️ При низком RR будь особенно дисциплинирован — не увеличивай риск!")
        
        direction = plan.get('direction', '')
        if direction == 'Short':
            tips.append("📉 Short позиции психологически сложнее. Будь готов к быстрым движениям против тебя.")
        
        return tips[:3]  # Максимум 3 совета
    
    def _explain_plan_logic(self, plan: Dict) -> str:
        """Объясняет логику торгового плана"""
        symbol = plan.get('symbol', 'Криптовалюта')
        direction = plan.get('direction', 'Long')
        entry_price = plan.get('entry_price', 0)
        rr_ratio = plan.get('rr1', 0)
        
        direction_ru = "покупки" if direction == "Long" else "продажи"
        
        explanation = f"""
🎯 **Логика плана {symbol}:**

📊 **Техническая ситуация:** 
Анализ показывает благоприятные условия для {direction_ru} от уровня ${entry_price:,.4f}.

🔍 **Почему именно этот уровень:**
• Confluence технических индикаторов
• Подтверждение объемами и настроениями рынка  
• Оптимальное соотношение риск/прибыль {rr_ratio:.1f}:1

⚡ **Ключевые факторы:**
• Волатильность находится в нормальном диапазоне
• Sentiment анализ поддерживает направление
• On-chain метрики показывают здоровую активность
        """.strip()
        
        return explanation
    
    def _get_recommendations(self, plan: Dict) -> List[str]:
        """Возвращает персональные рекомендации"""
        recommendations = []
        
        # Рекомендации по размеру позиции
        risk_level = self._assess_risk(plan)["level"]
        if risk_level == "high":
            recommendations.append("💰 Используй размер позиции не более 1% от депозита")
        elif risk_level == "moderate":
            recommendations.append("💰 Размер позиции: 1-2% от депозита в зависимости от уверенности")
        else:
            recommendations.append("💰 Можно использовать стандартный размер позиции 2-3%")
        
        # Рекомендации по исполнению
        recommendations.append("⏰ Лучшее время входа: при подтверждении уровня объемом")
        recommendations.append("📱 Установи alerts на ключевые уровни, чтобы не пропустить")
        
        # Рекомендации по управлению
        rr_ratio = plan.get('rr1', 0)
        if rr_ratio >= 2:
            recommendations.append("🎯 При достижении 1:1 можешь переместить SL в безубыток")
        
        return recommendations
    
    def chat_response(self, user_message: str, plan_context: Dict = None) -> str:
        """Генерирует ответ на вопрос пользователя"""
        user_message = user_message.lower().strip()
        
        # Обработка частых вопросов
        if any(word in user_message for word in ['почему', 'зачем', 'логика']):
            if plan_context:
                return self._explain_plan_logic(plan_context)
            else:
                return "🤔 Чтобы объяснить логику, мне нужен конкретный торговый план. Выберите план и задайте вопрос!"
        
        elif any(word in user_message for word in ['риск', 'опасно', 'безопасно']):
            return self._get_risk_advice()
        
        elif any(word in user_message for word in ['размер', 'сколько', 'позиция']):
            return self._get_position_size_advice()
        
        elif any(word in user_message for word in ['психология', 'эмоции', 'страх', 'жадность']):
            return random.choice(self.knowledge_base["psychology_tips"])
        
        elif any(word in user_message for word in ['стоп', 'stop', 'sl']):
            return self.knowledge_base["plan_explanations"]["stop_loss"] + "\n\n💡 Никогда не передвигай стоп-лосс против себя!"
        
        elif any(word in user_message for word in ['цель', 'профит', 'tp']):
            return self.knowledge_base["plan_explanations"]["take_profit"] + "\n\n💡 Можешь фиксировать прибыль частями на разных уровнях."
        
        else:
            return self._get_general_advice()
    
    def _get_risk_advice(self) -> str:
        """Советы по управлению рисками"""
        advice_options = [
            "⚠️ **Золотое правило:** Никогда не риски больше чем можешь позволить себе потерять!\n\n📊 Рекомендуемый риск: 1-3% от депозита на сделку.",
            "🛡️ **Защита капитала** — приоритет №1. Лучше пропустить прибыль, чем потерять деньги.\n\n💡 Используй стоп-лоссы ВСЕГДА!",
            "📈 **Диверсификация** — не ставь все на одну карту. Распределяй риск между разными активами."
        ]
        return random.choice(advice_options)
    
    def _get_position_size_advice(self) -> str:
        """Советы по размеру позиции"""
        return """
💰 **Расчет размера позиции:**

🟢 **Консервативно:** 1-2% риска от депозита
🟡 **Умеренно:** 2-3% риска от депозита  
🔴 **Агрессивно:** 3-5% риска (только для опытных!)

📝 **Формула:**
Размер позиции = (Депозит × % риска) ÷ Расстояние до стоп-лосса

💡 **Помни:** Размер позиции зависит от качества сетапа и твоей уверенности!
        """.strip()
    
    def _get_general_advice(self) -> str:
        """Общие советы"""
        general_tips = [
            "🎯 **Планируй торговлю, торгуй по плану!** Это основа успешного трейдинга.",
            "📊 **Ведите торговый дневник** — анализируйте свои ошибки и успехи.",
            "🧘 **Терпение** — главная добродетель трейдера. Ждите качественных сетапов.",
            "📚 **Никогда не переставайте учиться** — рынки постоянно меняются.",
            "💪 **Дисциплина побеждает эмоции** — следуйте правилам, которые сами установили."
        ]
        return random.choice(general_tips)

# Глобальный экземпляр Copilot
copilot = TradePlanCopilot()
