# symbol_utils.py

def normalize_symbol_for_social(symbol):
    """
    Преобразует торговую пару в чистый тикер для соцсентимента и новостей.
    Например: BTCUSDT -> BTC
    """
    return (symbol.replace('USDT', '')
                  .replace('BUSD', '')
                  .replace('USD', '')
                  .upper())


def normalize_symbol_for_trading(symbol):
    """
    Оставляет торговую пару без изменений для трейдинга.
    Например: BTCUSDT -> BTCUSDT
    """
    return symbol.upper()


def normalize_symbol_for_onchain(symbol):
    """
    Преобразует торговую пару в slug для ончейн-метрик через Santiment.
    Использует общий mapping из whale-модуля.
    Например: BTCUSDT -> bitcoin
    """
    return normalize_symbol_for_whales(symbol)


def normalize_symbol_for_whales(symbol):
    """
    Преобразует торговую пару в слаг для китовой аналитики и on-chain анализа.
    Например: BTCUSDT -> bitcoin
    """
    mapping = {
        "BTCUSDT": "bitcoin",
        "ETHUSDT": "ethereum",
        "SOLUSDT": "solana",
        "ADAUSDT": "cardano",
        "BNBUSDT": "binancecoin",
        "XRPUSDT": "ripple",
        "DOGEUSDT": "dogecoin",
        "DOTUSDT": "polkadot",
        "MATICUSDT": "polygon",
        "LTCUSDT": "litecoin",
        # Расширяй список по мере необходимости
    }
    return mapping.get(symbol.upper(), symbol.lower())
