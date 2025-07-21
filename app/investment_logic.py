def calculate_investment_limits(volume_ratio, volatility, predicted_accuracy, whale_score, sentiment_score):
    # Базовые коэффициенты
    base_min = 500
    base_max = 10000

    # Влияние факторов (веса можно калибровать в AutoML)
    factor = predicted_accuracy / 100
    volatility_factor = 1 - min(volatility / 2000, 1)
    sentiment_factor = (sentiment_score + 1) / 2  # [-1,1] -> [0,1]
    whale_factor = 1 - abs(whale_score) / 1000000  # нормализация
    volume_factor = min(volume_ratio, 2) / 2

    # Вычисляем модификаторы
    modifier = factor * volatility_factor * sentiment_factor * whale_factor * volume_factor

    # Считаем суммы
    min_amount = base_min * (0.8 + modifier)
    max_amount = base_max * (0.8 + modifier * 0.7)

    # Гарантируем допустимые границы
    min_amount = max(100, round(min_amount, 2))
    max_amount = max(min_amount + 100, round(max_amount, 2))

    return min_amount, max_amount

def calculate_success_probabilities(predicted_accuracy, min_amount, max_amount):
    base = predicted_accuracy
    min_success = base - (min_amount / 10000) * 10  # чем больше сумма, тем больше риск
    max_success = base - (max_amount / 10000) * 12

    # Ограничение в пределах 0-100
    min_success = round(min(max(min_success, 0), 100), 2)
    max_success = round(min(max(max_success, 0), 100), 2)

    return min_success, max_success