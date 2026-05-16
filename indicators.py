from __future__ import annotations

import math
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from cryptosignal_lab.models import Candle

Number = Optional[float]


def latest(values: Sequence[Number]) -> Number:
    for value in reversed(values):
        if value is not None and not math.isnan(value):
            return value
    return None


def last_n(values: Sequence[Number], count: int) -> List[float]:
    out: List[float] = []
    for value in reversed(values):
        if value is not None and not math.isnan(value):
            out.append(value)
        if len(out) == count:
            break
    return list(reversed(out))


def closes(candles: Sequence[Candle]) -> List[float]:
    return [candle.close for candle in candles]


def highs(candles: Sequence[Candle]) -> List[float]:
    return [candle.high for candle in candles]


def lows(candles: Sequence[Candle]) -> List[float]:
    return [candle.low for candle in candles]


def volumes(candles: Sequence[Candle]) -> List[float]:
    return [candle.volume for candle in candles]


def sma(values: Sequence[Number], period: int) -> List[Number]:
    result: List[Number] = [None] * len(values)
    window: List[float] = []
    for index, value in enumerate(values):
        if value is None:
            window.clear()
            continue
        window.append(value)
        if len(window) > period:
            window.pop(0)
        if len(window) == period:
            result[index] = sum(window) / period
    return result


def ema(values: Sequence[Number], period: int) -> List[Number]:
    result: List[Number] = [None] * len(values)
    alpha = 2 / (period + 1)
    seed: List[float] = []
    previous: Number = None

    for index, value in enumerate(values):
        if value is None:
            continue
        if previous is None:
            seed.append(value)
            if len(seed) == period:
                previous = sum(seed) / period
                result[index] = previous
            continue
        previous = value * alpha + previous * (1 - alpha)
        result[index] = previous
    return result


def wma(values: Sequence[Number], period: int) -> List[Number]:
    result: List[Number] = [None] * len(values)
    weights = list(range(1, period + 1))
    weight_sum = sum(weights)
    for index in range(period - 1, len(values)):
        window = values[index - period + 1 : index + 1]
        if any(value is None for value in window):
            continue
        result[index] = sum(float(value) * weight for value, weight in zip(window, weights)) / weight_sum
    return result


def hma(values: Sequence[Number], period: int) -> List[Number]:
    half = max(1, period // 2)
    root = max(1, int(math.sqrt(period)))
    fast = wma(values, half)
    slow = wma(values, period)
    diff: List[Number] = []
    for fast_value, slow_value in zip(fast, slow):
        diff.append(None if fast_value is None or slow_value is None else 2 * fast_value - slow_value)
    return wma(diff, root)


def rolling_min(values: Sequence[float], period: int) -> List[Number]:
    result: List[Number] = [None] * len(values)
    for index in range(period - 1, len(values)):
        result[index] = min(values[index - period + 1 : index + 1])
    return result


def rolling_max(values: Sequence[float], period: int) -> List[Number]:
    result: List[Number] = [None] * len(values)
    for index in range(period - 1, len(values)):
        result[index] = max(values[index - period + 1 : index + 1])
    return result


def rma(values: Sequence[Number], period: int) -> List[Number]:
    result: List[Number] = [None] * len(values)
    seed: List[float] = []
    previous: Number = None
    for index, value in enumerate(values):
        if value is None:
            continue
        if previous is None:
            seed.append(value)
            if len(seed) == period:
                previous = sum(seed) / period
                result[index] = previous
            continue
        previous = (previous * (period - 1) + value) / period
        result[index] = previous
    return result


def rsi(values: Sequence[float], period: int = 14) -> List[Number]:
    gains: List[Number] = [None]
    losses: List[Number] = [None]
    for index in range(1, len(values)):
        change = values[index] - values[index - 1]
        gains.append(max(change, 0.0))
        losses.append(abs(min(change, 0.0)))

    avg_gain = rma(gains, period)
    avg_loss = rma(losses, period)
    result: List[Number] = [None] * len(values)
    for index, (gain, loss) in enumerate(zip(avg_gain, avg_loss)):
        if gain is None or loss is None:
            continue
        if loss == 0:
            result[index] = 100.0
        else:
            rs = gain / loss
            result[index] = 100 - (100 / (1 + rs))
    return result


def stochastic(candles: Sequence[Candle], period: int = 14, smooth: int = 3) -> Tuple[List[Number], List[Number]]:
    close_values = closes(candles)
    high_values = highs(candles)
    low_values = lows(candles)
    k_values: List[Number] = [None] * len(candles)
    for index in range(period - 1, len(candles)):
        low_min = min(low_values[index - period + 1 : index + 1])
        high_max = max(high_values[index - period + 1 : index + 1])
        spread = high_max - low_min
        k_values[index] = 50.0 if spread == 0 else (close_values[index] - low_min) / spread * 100
    d_values = sma(k_values, smooth)
    return k_values, d_values


def stoch_rsi(values: Sequence[float], rsi_period: int = 14, stoch_period: int = 14, smooth: int = 3) -> Tuple[List[Number], List[Number]]:
    rsi_values = rsi(values, rsi_period)
    k_values: List[Number] = [None] * len(values)
    for index in range(stoch_period - 1, len(values)):
        window = rsi_values[index - stoch_period + 1 : index + 1]
        if any(value is None for value in window):
            continue
        low_value = min(float(value) for value in window)
        high_value = max(float(value) for value in window)
        spread = high_value - low_value
        k_values[index] = 50.0 if spread == 0 else (float(rsi_values[index]) - low_value) / spread * 100
    d_values = sma(k_values, smooth)
    return k_values, d_values


def williams_r(candles: Sequence[Candle], period: int = 14) -> List[Number]:
    result: List[Number] = [None] * len(candles)
    close_values = closes(candles)
    high_values = highs(candles)
    low_values = lows(candles)
    for index in range(period - 1, len(candles)):
        high_max = max(high_values[index - period + 1 : index + 1])
        low_min = min(low_values[index - period + 1 : index + 1])
        spread = high_max - low_min
        result[index] = -50.0 if spread == 0 else (high_max - close_values[index]) / spread * -100
    return result


def cci(candles: Sequence[Candle], period: int = 20) -> List[Number]:
    typical = [(candle.high + candle.low + candle.close) / 3 for candle in candles]
    average = sma(typical, period)
    result: List[Number] = [None] * len(candles)
    for index in range(period - 1, len(candles)):
        avg = average[index]
        if avg is None:
            continue
        window = typical[index - period + 1 : index + 1]
        mean_deviation = sum(abs(value - avg) for value in window) / period
        result[index] = 0.0 if mean_deviation == 0 else (typical[index] - avg) / (0.015 * mean_deviation)
    return result


def true_range(candles: Sequence[Candle]) -> List[Number]:
    result: List[Number] = [None] * len(candles)
    if not candles:
        return result
    result[0] = candles[0].high - candles[0].low
    for index in range(1, len(candles)):
        candle = candles[index]
        previous_close = candles[index - 1].close
        result[index] = max(
            candle.high - candle.low,
            abs(candle.high - previous_close),
            abs(candle.low - previous_close),
        )
    return result


def atr(candles: Sequence[Candle], period: int = 14) -> List[Number]:
    return rma(true_range(candles), period)


def adx(candles: Sequence[Candle], period: int = 14) -> Dict[str, List[Number]]:
    plus_dm: List[Number] = [None] * len(candles)
    minus_dm: List[Number] = [None] * len(candles)
    tr = true_range(candles)
    for index in range(1, len(candles)):
        up_move = candles[index].high - candles[index - 1].high
        down_move = candles[index - 1].low - candles[index].low
        plus_dm[index] = up_move if up_move > down_move and up_move > 0 else 0.0
        minus_dm[index] = down_move if down_move > up_move and down_move > 0 else 0.0

    atr_values = rma(tr, period)
    plus_smoothed = rma(plus_dm, period)
    minus_smoothed = rma(minus_dm, period)
    plus_di: List[Number] = [None] * len(candles)
    minus_di: List[Number] = [None] * len(candles)
    dx: List[Number] = [None] * len(candles)

    for index in range(len(candles)):
        if not atr_values[index]:
            continue
        plus_di[index] = 100 * float(plus_smoothed[index] or 0) / float(atr_values[index])
        minus_di[index] = 100 * float(minus_smoothed[index] or 0) / float(atr_values[index])
        total = float(plus_di[index] or 0) + float(minus_di[index] or 0)
        if total:
            dx[index] = 100 * abs(float(plus_di[index] or 0) - float(minus_di[index] or 0)) / total

    return {"adx": rma(dx, period), "plus_di": plus_di, "minus_di": minus_di}


def macd(values: Sequence[float], fast: int = 12, slow: int = 26, signal: int = 9) -> Dict[str, List[Number]]:
    fast_ema = ema(values, fast)
    slow_ema = ema(values, slow)
    macd_line: List[Number] = []
    for fast_value, slow_value in zip(fast_ema, slow_ema):
        macd_line.append(None if fast_value is None or slow_value is None else fast_value - slow_value)
    signal_line = ema(macd_line, signal)
    histogram: List[Number] = []
    for macd_value, signal_value in zip(macd_line, signal_line):
        histogram.append(None if macd_value is None or signal_value is None else macd_value - signal_value)
    return {"macd": macd_line, "signal": signal_line, "histogram": histogram}


def awesome_oscillator(candles: Sequence[Candle]) -> List[Number]:
    median_price = [(candle.high + candle.low) / 2 for candle in candles]
    fast = sma(median_price, 5)
    slow = sma(median_price, 34)
    return [None if a is None or b is None else a - b for a, b in zip(fast, slow)]


def momentum(values: Sequence[float], period: int = 10) -> List[Number]:
    result: List[Number] = [None] * len(values)
    for index in range(period, len(values)):
        result[index] = values[index] - values[index - period]
    return result


def bollinger(values: Sequence[float], period: int = 20, deviations: float = 2.0) -> Dict[str, List[Number]]:
    middle = sma(values, period)
    upper: List[Number] = [None] * len(values)
    lower: List[Number] = [None] * len(values)
    width: List[Number] = [None] * len(values)
    for index in range(period - 1, len(values)):
        avg = middle[index]
        if avg is None:
            continue
        window = values[index - period + 1 : index + 1]
        variance = sum((value - avg) ** 2 for value in window) / period
        stdev = math.sqrt(variance)
        upper[index] = avg + deviations * stdev
        lower[index] = avg - deviations * stdev
        width[index] = (upper[index] - lower[index]) / avg if avg else None
    return {"middle": middle, "upper": upper, "lower": lower, "width": width}


def keltner_channels(candles: Sequence[Candle], period: int = 20, atr_period: int = 10, multiplier: float = 2.0) -> Dict[str, List[Number]]:
    close_values = closes(candles)
    middle = ema(close_values, period)
    atr_values = atr(candles, atr_period)
    upper: List[Number] = [None] * len(candles)
    lower: List[Number] = [None] * len(candles)
    for index, (mid, range_value) in enumerate(zip(middle, atr_values)):
        if mid is None or range_value is None:
            continue
        upper[index] = mid + multiplier * range_value
        lower[index] = mid - multiplier * range_value
    return {"middle": middle, "upper": upper, "lower": lower}


def obv(candles: Sequence[Candle]) -> List[Number]:
    if not candles:
        return []
    result: List[Number] = [0.0]
    for index in range(1, len(candles)):
        if candles[index].close > candles[index - 1].close:
            result.append(float(result[-1] or 0) + candles[index].volume)
        elif candles[index].close < candles[index - 1].close:
            result.append(float(result[-1] or 0) - candles[index].volume)
        else:
            result.append(result[-1])
    return result


def vwap(candles: Sequence[Candle]) -> List[Number]:
    result: List[Number] = []
    cumulative_value = 0.0
    cumulative_volume = 0.0
    for candle in candles:
        typical = (candle.high + candle.low + candle.close) / 3
        cumulative_value += typical * candle.volume
        cumulative_volume += candle.volume
        result.append(None if cumulative_volume == 0 else cumulative_value / cumulative_volume)
    return result


def vwma(candles: Sequence[Candle], period: int = 20) -> List[Number]:
    result: List[Number] = [None] * len(candles)
    for index in range(period - 1, len(candles)):
        window = candles[index - period + 1 : index + 1]
        volume_sum = sum(candle.volume for candle in window)
        if volume_sum:
            result[index] = sum(candle.close * candle.volume for candle in window) / volume_sum
    return result


def chaikin_money_flow(candles: Sequence[Candle], period: int = 20) -> List[Number]:
    result: List[Number] = [None] * len(candles)
    money_flow_volume: List[float] = []
    for candle in candles:
        spread = candle.high - candle.low
        multiplier = 0.0 if spread == 0 else ((candle.close - candle.low) - (candle.high - candle.close)) / spread
        money_flow_volume.append(multiplier * candle.volume)
    for index in range(period - 1, len(candles)):
        volume_sum = sum(candle.volume for candle in candles[index - period + 1 : index + 1])
        if volume_sum:
            result[index] = sum(money_flow_volume[index - period + 1 : index + 1]) / volume_sum
    return result


def ichimoku(candles: Sequence[Candle]) -> Dict[str, List[Number]]:
    high_values = highs(candles)
    low_values = lows(candles)
    conversion: List[Number] = [None] * len(candles)
    base: List[Number] = [None] * len(candles)
    span_a: List[Number] = [None] * len(candles)
    span_b: List[Number] = [None] * len(candles)

    for index in range(len(candles)):
        if index >= 8:
            conversion[index] = (max(high_values[index - 8 : index + 1]) + min(low_values[index - 8 : index + 1])) / 2
        if index >= 25:
            base[index] = (max(high_values[index - 25 : index + 1]) + min(low_values[index - 25 : index + 1])) / 2
        if conversion[index] is not None and base[index] is not None:
            span_a[index] = (float(conversion[index]) + float(base[index])) / 2
        if index >= 51:
            span_b[index] = (max(high_values[index - 51 : index + 1]) + min(low_values[index - 51 : index + 1])) / 2

    return {"conversion": conversion, "base": base, "span_a": span_a, "span_b": span_b}


def parabolic_sar(candles: Sequence[Candle], acceleration: float = 0.02, maximum: float = 0.2) -> List[Number]:
    if len(candles) < 2:
        return [None] * len(candles)

    result: List[Number] = [None] * len(candles)
    long_trend = candles[1].close >= candles[0].close
    sar = candles[0].low if long_trend else candles[0].high
    extreme = candles[1].high if long_trend else candles[1].low
    af = acceleration
    result[1] = sar

    for index in range(2, len(candles)):
        previous_sar = sar
        sar = previous_sar + af * (extreme - previous_sar)
        candle = candles[index]

        if long_trend:
            sar = min(sar, candles[index - 1].low, candles[index - 2].low)
            if candle.low < sar:
                long_trend = False
                sar = extreme
                extreme = candle.low
                af = acceleration
            elif candle.high > extreme:
                extreme = candle.high
                af = min(af + acceleration, maximum)
        else:
            sar = max(sar, candles[index - 1].high, candles[index - 2].high)
            if candle.high > sar:
                long_trend = True
                sar = extreme
                extreme = candle.high
                af = acceleration
            elif candle.low < extreme:
                extreme = candle.low
                af = min(af + acceleration, maximum)

        result[index] = sar
    return result


def pivot_points(candle: Candle) -> Dict[str, float]:
    pivot = (candle.high + candle.low + candle.close) / 3
    return {
        "pivot": pivot,
        "r1": 2 * pivot - candle.low,
        "s1": 2 * pivot - candle.high,
        "r2": pivot + (candle.high - candle.low),
        "s2": pivot - (candle.high - candle.low),
        "r3": candle.high + 2 * (pivot - candle.low),
        "s3": candle.low - 2 * (candle.high - pivot),
    }


def build_indicator_snapshot(candles: Sequence[Candle]) -> Dict[str, float]:
    close_values = closes(candles)
    macd_values = macd(close_values)
    adx_values = adx(candles)
    stochastic_k, stochastic_d = stochastic(candles)
    stoch_rsi_k, stoch_rsi_d = stoch_rsi(close_values)
    bollinger_values = bollinger(close_values)
    keltner_values = keltner_channels(candles)
    ichimoku_values = ichimoku(candles)

    snapshot = {
        "close": candles[-1].close,
        "sma_20": latest(sma(close_values, 20)),
        "sma_50": latest(sma(close_values, 50)),
        "sma_200": latest(sma(close_values, 200)),
        "ema_9": latest(ema(close_values, 9)),
        "ema_21": latest(ema(close_values, 21)),
        "ema_50": latest(ema(close_values, 50)),
        "ema_200": latest(ema(close_values, 200)),
        "hma_21": latest(hma(close_values, 21)),
        "vwma_20": latest(vwma(candles, 20)),
        "rsi_14": latest(rsi(close_values, 14)),
        "stoch_k": latest(stochastic_k),
        "stoch_d": latest(stochastic_d),
        "stoch_rsi_k": latest(stoch_rsi_k),
        "stoch_rsi_d": latest(stoch_rsi_d),
        "cci_20": latest(cci(candles, 20)),
        "williams_r": latest(williams_r(candles, 14)),
        "adx_14": latest(adx_values["adx"]),
        "plus_di": latest(adx_values["plus_di"]),
        "minus_di": latest(adx_values["minus_di"]),
        "ao": latest(awesome_oscillator(candles)),
        "momentum_10": latest(momentum(close_values, 10)),
        "macd": latest(macd_values["macd"]),
        "macd_signal": latest(macd_values["signal"]),
        "macd_histogram": latest(macd_values["histogram"]),
        "atr_14": latest(atr(candles, 14)),
        "bb_middle": latest(bollinger_values["middle"]),
        "bb_upper": latest(bollinger_values["upper"]),
        "bb_lower": latest(bollinger_values["lower"]),
        "bb_width": latest(bollinger_values["width"]),
        "kc_middle": latest(keltner_values["middle"]),
        "kc_upper": latest(keltner_values["upper"]),
        "kc_lower": latest(keltner_values["lower"]),
        "obv": latest(obv(candles)),
        "vwap": latest(vwap(candles)),
        "cmf_20": latest(chaikin_money_flow(candles, 20)),
        "ichimoku_conversion": latest(ichimoku_values["conversion"]),
        "ichimoku_base": latest(ichimoku_values["base"]),
        "ichimoku_span_a": latest(ichimoku_values["span_a"]),
        "ichimoku_span_b": latest(ichimoku_values["span_b"]),
        "psar": latest(parabolic_sar(candles)),
    }
    snapshot.update({f"pivot_{key}": value for key, value in pivot_points(candles[-2] if len(candles) > 1 else candles[-1]).items()})
    return {key: value for key, value in snapshot.items() if value is not None}


def slope(values: Sequence[Number], lookback: int = 5) -> Optional[float]:
    points = last_n(values, lookback)
    if len(points) < lookback:
        return None
    return points[-1] - points[0]


def percentage_distance(price: float, level: Optional[float]) -> Optional[float]:
    if level is None or level == 0:
        return None
    return (price - level) / level * 100


def safe_float(value: object) -> Optional[float]:
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None
