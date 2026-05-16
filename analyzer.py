from __future__ import annotations

from typing import Dict, Iterable, List, Optional

from cryptosignal_lab.data.bitunix import BitunixFuturesClient
from cryptosignal_lab.data.sample import sample_candles
from cryptosignal_lab.models import MultiTimeframeReport, TimeframeReport
from cryptosignal_lab.scoring import aggregate_reports, score_timeframe


DEFAULT_TIMEFRAME_WEIGHTS = {
    "1m": 0.6,
    "3m": 0.7,
    "5m": 0.8,
    "15m": 1.0,
    "30m": 1.1,
    "1h": 1.3,
    "2h": 1.45,
    "4h": 1.6,
    "6h": 1.75,
    "8h": 1.85,
    "12h": 1.9,
    "1d": 2.0,
}


class AnalysisEngine:
    def __init__(
        self,
        source: str = "bitunix",
        limit: int = 200,
        kline_type: str = "LAST_PRICE",
        timeout: float = 12.0,
        sample: bool = False,
        allow_sample_fallback: bool = False,
        timeframe_weights: Optional[Dict[str, float]] = None,
    ) -> None:
        self.source = source
        self.limit = limit
        self.kline_type = kline_type
        self.timeout = timeout
        self.sample = sample
        self.allow_sample_fallback = allow_sample_fallback
        self.timeframe_weights = timeframe_weights or DEFAULT_TIMEFRAME_WEIGHTS
        self.bitunix = BitunixFuturesClient(timeout=timeout)

    def analyze_timeframe(self, symbol: str, timeframe: str) -> TimeframeReport:
        candles = self._fetch_candles(symbol, timeframe)
        source = candles[-1].source if candles else self.source
        return score_timeframe(symbol=symbol.upper(), timeframe=timeframe, source=source, candles=candles)

    def analyze(self, symbol: str, timeframes: Iterable[str]) -> MultiTimeframeReport:
        reports: List[TimeframeReport] = []
        for timeframe in timeframes:
            reports.append(self.analyze_timeframe(symbol, timeframe))
        probabilities, recommendation, confidence = aggregate_reports(reports, self.timeframe_weights)
        sources = {report.source for report in reports}
        return MultiTimeframeReport(
            symbol=symbol.upper(),
            source=reports[0].source if len(sources) == 1 else "mixed",
            reports=reports,
            probabilities=probabilities,
            recommendation=recommendation,
            confidence=confidence,
        )

    def _fetch_candles(self, symbol: str, timeframe: str):
        if self.sample:
            return sample_candles(symbol, timeframe, self.limit)

        if self.source != "bitunix":
            raise ValueError(f"Unsupported source: {self.source}")

        try:
            return self.bitunix.fetch_ohlcv(
                symbol=symbol,
                interval=timeframe,
                limit=self.limit,
                kline_type=self.kline_type,
            )
        except Exception:
            if not self.allow_sample_fallback:
                raise
            return sample_candles(symbol, timeframe, self.limit)
