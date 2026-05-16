from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Tuple

from cryptosignal_lab.models import Candle


@dataclass(frozen=True)
class PatternSignal:
    name: str
    direction: int
    strength: float
    message: str


def candle_body(candle: Candle) -> float:
    return abs(candle.close - candle.open)


def candle_range(candle: Candle) -> float:
    return max(candle.high - candle.low, 1e-12)


def detect_candlestick_patterns(candles: Sequence[Candle]) -> List[PatternSignal]:
    if len(candles) < 3:
        return []

    signals: List[PatternSignal] = []
    current = candles[-1]
    previous = candles[-2]
    third = candles[-3]

    body = candle_body(current)
    full_range = candle_range(current)
    upper_wick = current.high - max(current.open, current.close)
    lower_wick = min(current.open, current.close) - current.low

    if body / full_range < 0.12:
        signals.append(PatternSignal("doji", 0, 0.55, "Doji: рынок показывает нерешительность."))

    if lower_wick > body * 2.2 and upper_wick < body * 0.8 and current.close > current.open:
        signals.append(PatternSignal("hammer", 1, 0.72, "Hammer: возможная бычья реакция после выкупа снизу."))

    if upper_wick > body * 2.2 and lower_wick < body * 0.8 and current.close < current.open:
        signals.append(PatternSignal("shooting_star", -1, 0.72, "Shooting Star: возможное медвежье давление сверху."))

    previous_bearish = previous.close < previous.open
    previous_bullish = previous.close > previous.open
    current_bullish = current.close > current.open
    current_bearish = current.close < current.open

    if previous_bearish and current_bullish and current.open <= previous.close and current.close >= previous.open:
        signals.append(PatternSignal("bullish_engulfing", 1, 0.8, "Bullish engulfing: покупатель перекрыл тело прошлой свечи."))

    if previous_bullish and current_bearish and current.open >= previous.close and current.close <= previous.open:
        signals.append(PatternSignal("bearish_engulfing", -1, 0.8, "Bearish engulfing: продавец перекрыл тело прошлой свечи."))

    if third.close < third.open and candle_body(previous) / candle_range(previous) < 0.35 and current.close > current.open:
        midpoint = (third.open + third.close) / 2
        if current.close > midpoint:
            signals.append(PatternSignal("morning_star", 1, 0.82, "Morning Star: трехсвечная бычья разворотная структура."))

    return signals


def find_swings(candles: Sequence[Candle], wing: int = 3) -> Tuple[List[Tuple[int, float]], List[Tuple[int, float]]]:
    swing_highs: List[Tuple[int, float]] = []
    swing_lows: List[Tuple[int, float]] = []
    if len(candles) < wing * 2 + 1:
        return swing_highs, swing_lows

    for index in range(wing, len(candles) - wing):
        local = candles[index - wing : index + wing + 1]
        high = candles[index].high
        low = candles[index].low
        if high == max(candle.high for candle in local):
            swing_highs.append((index, high))
        if low == min(candle.low for candle in local):
            swing_lows.append((index, low))
    return swing_highs, swing_lows


def market_structure(candles: Sequence[Candle]) -> Dict[str, object]:
    recent = candles[-100:]
    offset = len(candles) - len(recent)
    highs, lows = find_swings(recent)
    highs = [(index + offset, value) for index, value in highs]
    lows = [(index + offset, value) for index, value in lows]
    close = candles[-1].close

    trend = "mixed"
    direction = 0
    if len(highs) >= 2 and len(lows) >= 2:
        higher_highs = highs[-1][1] > highs[-2][1]
        higher_lows = lows[-1][1] > lows[-2][1]
        lower_highs = highs[-1][1] < highs[-2][1]
        lower_lows = lows[-1][1] < lows[-2][1]
        if higher_highs and higher_lows:
            trend = "uptrend"
            direction = 1
        elif lower_highs and lower_lows:
            trend = "downtrend"
            direction = -1

    last_high = highs[-1][1] if highs else None
    last_low = lows[-1][1] if lows else None
    bos: Optional[str] = None
    choch: Optional[str] = None

    if last_high is not None and close > last_high:
        bos = "bullish_bos"
        if direction < 0:
            choch = "bullish_choch"
    if last_low is not None and close < last_low:
        bos = "bearish_bos"
        if direction > 0:
            choch = "bearish_choch"

    support, resistance = support_resistance(candles)
    return {
        "trend": trend,
        "direction": direction,
        "last_swing_high": last_high,
        "last_swing_low": last_low,
        "bos": bos,
        "choch": choch,
        "support": support,
        "resistance": resistance,
    }


def support_resistance(candles: Sequence[Candle], lookback: int = 80) -> Tuple[Optional[float], Optional[float]]:
    recent = candles[-lookback:]
    if len(recent) < 5:
        return None, None
    swing_highs, swing_lows = find_swings(recent, wing=2)
    support = swing_lows[-1][1] if swing_lows else min(candle.low for candle in recent)
    resistance = swing_highs[-1][1] if swing_highs else max(candle.high for candle in recent)
    return support, resistance
