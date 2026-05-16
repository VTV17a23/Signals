from __future__ import annotations

from typing import Dict, List, Sequence, Tuple

from cryptosignal_lab import indicators
from cryptosignal_lab.models import Candle, SignalEvidence, TimeframeReport
from cryptosignal_lab.patterns import detect_candlestick_patterns, market_structure


def score_timeframe(symbol: str, timeframe: str, source: str, candles: Sequence[Candle]) -> TimeframeReport:
    if len(candles) < 60:
        raise ValueError("Need at least 60 candles for a useful analysis.")

    snapshot = indicators.build_indicator_snapshot(candles)
    evidence: List[SignalEvidence] = []
    notes: List[str] = []
    close = candles[-1].close

    _score_trend(close, snapshot, evidence)
    _score_momentum(snapshot, evidence)
    _score_volatility(close, snapshot, evidence, notes)
    _score_volume(close, candles, snapshot, evidence)
    _score_ichimoku(close, snapshot, evidence)
    _score_levels(close, candles, snapshot, evidence)
    _score_structure(candles, evidence)
    _score_candles(candles, evidence)

    probabilities, confidence = probabilities_from_evidence(evidence)
    recommendation = recommendation_from_probabilities(probabilities)

    return TimeframeReport(
        symbol=symbol,
        timeframe=timeframe,
        source=source,
        candle_count=len(candles),
        last_candle=candles[-1],
        indicators=snapshot,
        probabilities=probabilities,
        recommendation=recommendation,
        confidence=confidence,
        evidence=sorted(evidence, key=lambda item: abs(item.signed_score), reverse=True),
        notes=notes,
    )


def add(evidence: List[SignalEvidence], name: str, category: str, direction: int, weight: float, strength: float, message: str, value: float | None = None) -> None:
    evidence.append(
        SignalEvidence(
            name=name,
            category=category,
            direction=direction,
            weight=weight,
            strength=max(0.0, min(1.0, strength)),
            message=message,
            value=value,
        )
    )


def _score_trend(close: float, snapshot: Dict[str, float], evidence: List[SignalEvidence]) -> None:
    ema9 = snapshot.get("ema_9")
    ema21 = snapshot.get("ema_21")
    ema50 = snapshot.get("ema_50")
    ema200 = snapshot.get("ema_200")
    sma50 = snapshot.get("sma_50")
    sma200 = snapshot.get("sma_200")
    psar = snapshot.get("psar")

    if ema9 and ema21 and ema50:
        if ema9 > ema21 > ema50:
            add(evidence, "ema_stack", "trend", 1, 1.45, 0.85, "EMA 9 > EMA 21 > EMA 50: трендовая структура в пользу LONG.", ema9)
        elif ema9 < ema21 < ema50:
            add(evidence, "ema_stack", "trend", -1, 1.45, 0.85, "EMA 9 < EMA 21 < EMA 50: трендовая структура в пользу SHORT.", ema9)
        elif close > ema21:
            add(evidence, "ema_bias", "trend", 1, 0.75, 0.5, "Цена выше EMA 21, локальный уклон вверх.", ema21)
        elif close < ema21:
            add(evidence, "ema_bias", "trend", -1, 0.75, 0.5, "Цена ниже EMA 21, локальный уклон вниз.", ema21)

    if ema200:
        distance = abs((close - ema200) / ema200)
        strength = min(1.0, 0.45 + distance * 10)
        if close > ema200:
            add(evidence, "price_vs_ema200", "trend", 1, 1.05, strength, "Цена выше EMA 200: старший тренд скорее бычий.", ema200)
        else:
            add(evidence, "price_vs_ema200", "trend", -1, 1.05, strength, "Цена ниже EMA 200: старший тренд скорее медвежий.", ema200)

    if sma50 and sma200:
        if sma50 > sma200:
            add(evidence, "sma_50_200", "trend", 1, 0.95, 0.75, "SMA 50 выше SMA 200: среднесрочный бычий фильтр.", sma50)
        elif sma50 < sma200:
            add(evidence, "sma_50_200", "trend", -1, 0.95, 0.75, "SMA 50 ниже SMA 200: среднесрочный медвежий фильтр.", sma50)

    if psar:
        if close > psar:
            add(evidence, "parabolic_sar", "trend", 1, 0.55, 0.65, "Цена выше Parabolic SAR.", psar)
        elif close < psar:
            add(evidence, "parabolic_sar", "trend", -1, 0.55, 0.65, "Цена ниже Parabolic SAR.", psar)


def _score_momentum(snapshot: Dict[str, float], evidence: List[SignalEvidence]) -> None:
    rsi = snapshot.get("rsi_14")
    if rsi is not None:
        if rsi < 30:
            add(evidence, "rsi_oversold", "momentum", 1, 1.0, min(1.0, (30 - rsi) / 15 + 0.45), "RSI ниже 30: перепроданность, возможен LONG-отскок.", rsi)
        elif rsi > 70:
            add(evidence, "rsi_overbought", "momentum", -1, 1.0, min(1.0, (rsi - 70) / 15 + 0.45), "RSI выше 70: перекупленность, возможен SHORT-откат.", rsi)
        elif rsi > 55:
            add(evidence, "rsi_bullish", "momentum", 1, 0.65, min(1.0, (rsi - 55) / 20 + 0.35), "RSI выше 55: momentum поддерживает LONG.", rsi)
        elif rsi < 45:
            add(evidence, "rsi_bearish", "momentum", -1, 0.65, min(1.0, (45 - rsi) / 20 + 0.35), "RSI ниже 45: momentum поддерживает SHORT.", rsi)
        else:
            add(evidence, "rsi_neutral", "momentum", 0, 0.45, 0.75, "RSI в нейтральной зоне.", rsi)

    macd_value = snapshot.get("macd")
    macd_signal = snapshot.get("macd_signal")
    macd_hist = snapshot.get("macd_histogram")
    if macd_value is not None and macd_signal is not None:
        direction = 1 if macd_value > macd_signal else -1
        message = "MACD выше signal: импульс в пользу LONG." if direction > 0 else "MACD ниже signal: импульс в пользу SHORT."
        add(evidence, "macd_cross_bias", "momentum", direction, 1.1, 0.75, message, macd_hist)

    adx = snapshot.get("adx_14")
    plus_di = snapshot.get("plus_di")
    minus_di = snapshot.get("minus_di")
    if adx is not None and plus_di is not None and minus_di is not None:
        if adx < 18:
            add(evidence, "adx_weak", "momentum", 0, 0.9, 0.8, "ADX ниже 18: тренд слабый, сигналу нужна осторожность.", adx)
        elif plus_di > minus_di:
            add(evidence, "adx_direction", "momentum", 1, 0.95, min(1.0, adx / 35), "ADX подтверждает бычье направление (+DI выше -DI).", adx)
        else:
            add(evidence, "adx_direction", "momentum", -1, 0.95, min(1.0, adx / 35), "ADX подтверждает медвежье направление (-DI выше +DI).", adx)

    for key, label in (("stoch_rsi_k", "Stoch RSI"), ("stoch_k", "Stochastic")):
        value = snapshot.get(key)
        if value is None:
            continue
        if value < 20:
            add(evidence, key, "momentum", 1, 0.55, 0.7, f"{label} ниже 20: зона перепроданности.", value)
        elif value > 80:
            add(evidence, key, "momentum", -1, 0.55, 0.7, f"{label} выше 80: зона перекупленности.", value)

    cci = snapshot.get("cci_20")
    if cci is not None:
        if cci < -100:
            add(evidence, "cci_oversold", "momentum", 1, 0.55, min(1.0, abs(cci) / 220), "CCI ниже -100: перепроданность.", cci)
        elif cci > 100:
            add(evidence, "cci_overbought", "momentum", -1, 0.55, min(1.0, abs(cci) / 220), "CCI выше 100: перекупленность.", cci)

    williams = snapshot.get("williams_r")
    if williams is not None:
        if williams < -80:
            add(evidence, "williams_r", "momentum", 1, 0.45, 0.65, "Williams %R ниже -80: перепроданность.", williams)
        elif williams > -20:
            add(evidence, "williams_r", "momentum", -1, 0.45, 0.65, "Williams %R выше -20: перекупленность.", williams)

    ao = snapshot.get("ao")
    if ao is not None:
        add(evidence, "awesome_oscillator", "momentum", 1 if ao > 0 else -1, 0.55, 0.6, "AO выше нуля." if ao > 0 else "AO ниже нуля.", ao)

    mom = snapshot.get("momentum_10")
    if mom is not None:
        add(evidence, "momentum_10", "momentum", 1 if mom > 0 else -1, 0.45, 0.55, "Momentum 10 положительный." if mom > 0 else "Momentum 10 отрицательный.", mom)


def _score_volatility(close: float, snapshot: Dict[str, float], evidence: List[SignalEvidence], notes: List[str]) -> None:
    bb_upper = snapshot.get("bb_upper")
    bb_lower = snapshot.get("bb_lower")
    bb_width = snapshot.get("bb_width")
    atr = snapshot.get("atr_14")

    if bb_upper and bb_lower:
        if close < bb_lower:
            add(evidence, "bollinger_lower", "volatility", 1, 0.75, 0.75, "Цена ниже нижней Bollinger Band: возможен mean-reversion LONG.", bb_lower)
        elif close > bb_upper:
            add(evidence, "bollinger_upper", "volatility", -1, 0.75, 0.75, "Цена выше верхней Bollinger Band: возможен mean-reversion SHORT.", bb_upper)

    if bb_width is not None and bb_width < 0.035:
        add(evidence, "bollinger_squeeze", "volatility", 0, 0.45, 0.65, "Bollinger width сжат: возможен будущий импульс, направление лучше подтверждать пробоем.", bb_width)

    if atr is not None:
        atr_pct = atr / close * 100 if close else 0
        if atr_pct > 4:
            notes.append(f"ATR {atr_pct:.2f}%: высокая волатильность, размер позиции лучше снижать.")


def _score_volume(close: float, candles: Sequence[Candle], snapshot: Dict[str, float], evidence: List[SignalEvidence]) -> None:
    vwap = snapshot.get("vwap")
    vwma = snapshot.get("vwma_20")
    cmf = snapshot.get("cmf_20")
    obv_values = indicators.obv(candles)
    obv_slope = indicators.slope(obv_values, lookback=8)

    if vwap:
        if close > vwap:
            add(evidence, "vwap", "volume", 1, 0.65, 0.65, "Цена выше VWAP: покупатели контролируют среднюю цену периода.", vwap)
        elif close < vwap:
            add(evidence, "vwap", "volume", -1, 0.65, 0.65, "Цена ниже VWAP: продавцы контролируют среднюю цену периода.", vwap)

    if vwma:
        if close > vwma:
            add(evidence, "vwma", "volume", 1, 0.45, 0.6, "Цена выше VWMA 20.", vwma)
        elif close < vwma:
            add(evidence, "vwma", "volume", -1, 0.45, 0.6, "Цена ниже VWMA 20.", vwma)

    if cmf is not None:
        if cmf > 0.05:
            add(evidence, "cmf", "volume", 1, 0.55, min(1.0, cmf * 6), "Chaikin Money Flow положительный: приток объема в покупки.", cmf)
        elif cmf < -0.05:
            add(evidence, "cmf", "volume", -1, 0.55, min(1.0, abs(cmf) * 6), "Chaikin Money Flow отрицательный: давление продаж.", cmf)

    if obv_slope is not None:
        direction = 1 if obv_slope > 0 else -1
        add(evidence, "obv_slope", "volume", direction, 0.55, 0.55, "OBV растет за последние свечи." if direction > 0 else "OBV снижается за последние свечи.", obv_slope)


def _score_ichimoku(close: float, snapshot: Dict[str, float], evidence: List[SignalEvidence]) -> None:
    span_a = snapshot.get("ichimoku_span_a")
    span_b = snapshot.get("ichimoku_span_b")
    conversion = snapshot.get("ichimoku_conversion")
    base = snapshot.get("ichimoku_base")
    if span_a is not None and span_b is not None:
        cloud_top = max(span_a, span_b)
        cloud_bottom = min(span_a, span_b)
        if close > cloud_top:
            add(evidence, "ichimoku_cloud", "trend", 1, 0.9, 0.75, "Цена выше облака Ichimoku.", cloud_top)
        elif close < cloud_bottom:
            add(evidence, "ichimoku_cloud", "trend", -1, 0.9, 0.75, "Цена ниже облака Ichimoku.", cloud_bottom)
        else:
            add(evidence, "ichimoku_cloud", "trend", 0, 0.7, 0.75, "Цена внутри облака Ichimoku: зона неопределенности.", close)

    if conversion is not None and base is not None:
        if conversion > base:
            add(evidence, "ichimoku_tk", "trend", 1, 0.45, 0.65, "Tenkan выше Kijun: локально бычий Ichimoku-фильтр.", conversion)
        elif conversion < base:
            add(evidence, "ichimoku_tk", "trend", -1, 0.45, 0.65, "Tenkan ниже Kijun: локально медвежий Ichimoku-фильтр.", conversion)


def _score_levels(close: float, candles: Sequence[Candle], snapshot: Dict[str, float], evidence: List[SignalEvidence]) -> None:
    structure = market_structure(candles)
    support = structure.get("support")
    resistance = structure.get("resistance")
    atr = snapshot.get("atr_14") or close * 0.01
    zone = max(atr * 0.7, close * 0.003)

    if isinstance(support, (int, float)) and close >= support:
        distance = close - support
        if distance <= zone:
            add(evidence, "near_support", "levels", 1, 0.8, 1 - distance / zone, "Цена рядом с поддержкой: LONG имеет лучший риск/профиль.", float(support))

    if isinstance(resistance, (int, float)) and close <= resistance:
        distance = resistance - close
        if distance <= zone:
            add(evidence, "near_resistance", "levels", -1, 0.8, 1 - distance / zone, "Цена рядом с сопротивлением: SHORT имеет лучший риск/профиль.", float(resistance))

    pivot = snapshot.get("pivot_pivot")
    if pivot is not None:
        if close > pivot:
            add(evidence, "pivot_bias", "levels", 1, 0.35, 0.55, "Цена выше classic pivot.", pivot)
        elif close < pivot:
            add(evidence, "pivot_bias", "levels", -1, 0.35, 0.55, "Цена ниже classic pivot.", pivot)


def _score_structure(candles: Sequence[Candle], evidence: List[SignalEvidence]) -> None:
    structure = market_structure(candles)
    trend = structure.get("trend")
    direction = int(structure.get("direction") or 0)
    if direction:
        add(evidence, "market_structure", "structure", direction, 1.15, 0.75, f"Market structure: {trend}.", None)

    bos = structure.get("bos")
    choch = structure.get("choch")
    if bos == "bullish_bos":
        add(evidence, "bos", "structure", 1, 0.95, 0.9, "Bullish BOS: цена пробила последний swing high.", None)
    elif bos == "bearish_bos":
        add(evidence, "bos", "structure", -1, 0.95, 0.9, "Bearish BOS: цена пробила последний swing low.", None)

    if choch == "bullish_choch":
        add(evidence, "choch", "structure", 1, 1.0, 0.85, "Bullish CHoCH: возможная смена характера рынка вверх.", None)
    elif choch == "bearish_choch":
        add(evidence, "choch", "structure", -1, 1.0, 0.85, "Bearish CHoCH: возможная смена характера рынка вниз.", None)


def _score_candles(candles: Sequence[Candle], evidence: List[SignalEvidence]) -> None:
    for pattern in detect_candlestick_patterns(candles):
        add(evidence, pattern.name, "candles", pattern.direction, 0.45 if pattern.direction == 0 else 0.7, pattern.strength, pattern.message, None)


def probabilities_from_evidence(evidence: Sequence[SignalEvidence]) -> Tuple[Dict[str, float], float]:
    long_score = 0.0
    short_score = 0.0
    neutral_score = 1.65

    for item in evidence:
        score = item.absolute_score
        if item.direction > 0:
            long_score += score
        elif item.direction < 0:
            short_score += score
        else:
            neutral_score += score

    conflict = min(long_score, short_score) * 0.35
    neutral_score += conflict
    total = max(long_score + short_score + neutral_score, 1e-9)

    probabilities = {
        "long": round(long_score / total * 100, 2),
        "short": round(short_score / total * 100, 2),
        "neutral": round(neutral_score / total * 100, 2),
    }
    confidence = round(max(probabilities["long"], probabilities["short"]) / 100, 3)
    return probabilities, confidence


def recommendation_from_probabilities(probabilities: Dict[str, float]) -> str:
    long_probability = probabilities["long"]
    short_probability = probabilities["short"]
    neutral_probability = probabilities["neutral"]
    margin = abs(long_probability - short_probability)

    if neutral_probability >= 42 or margin < 8:
        return "WAIT"
    if long_probability >= 68 and margin >= 18:
        return "STRONG_LONG"
    if short_probability >= 68 and margin >= 18:
        return "STRONG_SHORT"
    if long_probability >= 55 and margin >= 10:
        return "LONG"
    if short_probability >= 55 and margin >= 10:
        return "SHORT"
    if long_probability > short_probability:
        return "WEAK_LONG"
    if short_probability > long_probability:
        return "WEAK_SHORT"
    return "WAIT"


def aggregate_reports(reports: Sequence[TimeframeReport], timeframe_weights: Dict[str, float]) -> Tuple[Dict[str, float], str, float]:
    totals = {"long": 0.0, "short": 0.0, "neutral": 0.0}
    total_weight = 0.0
    for report in reports:
        weight = timeframe_weights.get(report.timeframe, 1.0)
        total_weight += weight
        for key in totals:
            totals[key] += report.probabilities[key] * weight

    if total_weight == 0:
        probabilities = {"long": 0.0, "short": 0.0, "neutral": 100.0}
    else:
        probabilities = {key: round(value / total_weight, 2) for key, value in totals.items()}

    recommendation = recommendation_from_probabilities(probabilities)
    confidence = round(max(probabilities["long"], probabilities["short"]) / 100, 3)
    return probabilities, recommendation, confidence
