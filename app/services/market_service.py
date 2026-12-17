import math
import time
from typing import Dict, List
from app.schemas import MarketTicker, TechnicalSignal

BASE_PRICES = {
    "BTCUSDT": {"name": "Bitcoin", "price": 64250.0, "volatility": 0.02},
    "ETHUSDT": {"name": "Ethereum", "price": 3480.0, "volatility": 0.025},
    "TONUSDT": {"name": "Toncoin", "price": 6.85, "volatility": 0.035},
    "SOLUSDT": {"name": "Solana", "price": 148.50, "volatility": 0.03},
    "BNBUSDT": {"name": "BNB", "price": 580.0, "volatility": 0.018},
    "NOTUSDT": {"name": "Notcoin", "price": 0.0165, "volatility": 0.05},
}

def get_live_price(symbol: str) -> float:
    sym = symbol.upper().replace("/", "")
    data = BASE_PRICES.get(sym, {"name": symbol, "price": 100.0, "volatility": 0.02})
    base = data["price"]
    vol = data["volatility"]
    t = time.time()
    wave1 = math.sin(t / 17.0 + hash(sym) % 10)
    wave2 = math.cos(t / 7.0 + hash(sym) % 7)
    drift = (wave1 * 0.7 + wave2 * 0.3) * vol
    price = round(base * (1.0 + drift), 4 if base < 10 else 2)
    return max(0.0001, price)

def get_ticker(symbol: str) -> MarketTicker:
    sym = symbol.upper().replace("/", "")
    info = BASE_PRICES.get(sym, {"name": symbol, "price": 100.0, "volatility": 0.02})
    curr = get_live_price(sym)
    base = info["price"]
    change_pct = round(((curr - base) / base) * 100, 2)
    high_24h = round(base * 1.045, 4 if base < 10 else 2)
    low_24h = round(base * 0.955, 4 if base < 10 else 2)
    volume_24h = round(base * 1250000.0 / curr, 2)

    sparkline = []
    for i in range(12, -1, -1):
        past_t = time.time() - (i * 120)
        w = math.sin(past_t / 17.0 + hash(sym) % 10)
        sparkline.append(round(base * (1.0 + w * info["volatility"]), 2))

    return MarketTicker(
        symbol=sym,
        name=info["name"],
        price=curr,
        change_24h=change_pct,
        high_24h=high_24h,
        low_24h=low_24h,
        volume_24h=volume_24h,
        sparkline=sparkline
    )

def get_all_tickers() -> List[MarketTicker]:
    return [get_ticker(sym) for sym in BASE_PRICES.keys()]

def get_technical_signals(symbol: str) -> TechnicalSignal:
    sym = symbol.upper().replace("/", "")
    price = get_live_price(sym)
    sym_hash = hash(sym)
    t = time.time()

    rsi = round(45.0 + 25.0 * math.sin(t / 25.0 + sym_hash % 5), 1)
    rsi = min(max(rsi, 15.0), 85.0)
    if rsi >= 70:
        rsi_status = "اشباع خرید (Overbought)"
    elif rsi <= 30:
        rsi_status = "اشباع فروش (Oversold)"
    else:
        rsi_status = "خنثی (Neutral)"

    macd = round(math.sin(t / 19.0) * 1.5, 3)
    macd_signal = "صعودی (Bullish)" if macd > 0 else "نزولی (Bearish)"

    ma_20 = round(price * 0.992, 2)
    ma_50 = round(price * 0.981, 2)
    trend = "صعودی (Bullish)" if price >= ma_20 else "نزولی (Bearish)"

    if rsi < 35 and macd > 0:
        overall = "STRONG_BUY"
    elif rsi < 50 and price > ma_20:
        overall = "BUY"
    elif rsi > 65 and macd < 0:
        overall = "STRONG_SELL"
    elif rsi > 55 and price < ma_20:
        overall = "SELL"
    else:
        overall = "NEUTRAL"

    return TechnicalSignal(
        symbol=sym,
        rsi=rsi,
        rsi_status=rsi_status,
        macd=macd,
        macd_signal=macd_signal,
        ma_20=ma_20,
        ma_50=ma_50,
        trend=trend,
        overall_signal=overall,
        support=round(price * 0.96, 2),
        resistance=round(price * 1.04, 2)
    )
