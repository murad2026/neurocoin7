# entry_window_logic.py

def calculate_entry_window_minutes(volatility, accuracy, whale_score, sentiment_score):
    """
    Рассчитывает оптимальную длину входного окна в минутах
    на основе волатильности, точности модели и других факторов.
    """
    base_window = 60  # базовое значение в минутах

    # Коэффициенты влияния
    volatility_weight = 0.3
    accuracy_weight = 0.4
    whale_weight = 0.2
    sentiment_weight = 0.1

    # Нормализация значений
    normalized_volatility = min(volatility / 2000, 1.5)  # ограничим до 1.5
    normalized_accuracy = max(min(accuracy / 100, 1), 0.7)  # от 0.7 до 1
    normalized_whale = max(min(abs(whale_score) / 1_000_000, 1), 0)
    normalized_sentiment = max(min((sentiment_score + 1) / 2, 1), 0)

    # Чем выше точность и сентимент — тем меньше окно
    # Чем выше волатильность и whale-инфлоу — тем больше окно
    influence = (
        (1 + volatility_weight * normalized_volatility) *
        (1 + whale_weight * normalized_whale)
    ) / (
        (1 + accuracy_weight * normalized_accuracy) *
        (1 + sentiment_weight * normalized_sentiment)
    )

    entry_minutes = int(base_window * influence)

    # Ограничения: минимум 15 мин, максимум 120
    return max(15, min(entry_minutes, 120))
