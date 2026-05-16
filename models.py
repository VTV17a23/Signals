from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional


@dataclass(frozen=True)
class Candle:
    timestamp: int
    open: float
    high: float
    low: float
    close: float
    volume: float
    quote_volume: Optional[float] = None
    source: str = ""

    @property
    def dt(self) -> datetime:
        return datetime.fromtimestamp(self.timestamp / 1000, tz=timezone.utc)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "timestamp": self.timestamp,
            "time_utc": self.dt.isoformat(),
            "open": self.open,
            "high": self.high,
            "low": self.low,
            "close": self.close,
            "volume": self.volume,
            "quote_volume": self.quote_volume,
            "source": self.source,
        }


@dataclass(frozen=True)
class SignalEvidence:
    name: str
    category: str
    direction: int
    weight: float
    strength: float
    message: str
    value: Optional[float] = None

    @property
    def signed_score(self) -> float:
        return self.direction * self.weight * self.strength

    @property
    def absolute_score(self) -> float:
        return self.weight * self.strength

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "category": self.category,
            "direction": self.direction,
            "weight": self.weight,
            "strength": self.strength,
            "score": self.signed_score,
            "message": self.message,
            "value": self.value,
        }


@dataclass
class TimeframeReport:
    symbol: str
    timeframe: str
    source: str
    candle_count: int
    last_candle: Candle
    indicators: Dict[str, Any]
    probabilities: Dict[str, float]
    recommendation: str
    confidence: float
    evidence: List[SignalEvidence] = field(default_factory=list)
    notes: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "symbol": self.symbol,
            "timeframe": self.timeframe,
            "source": self.source,
            "candle_count": self.candle_count,
            "last_candle": self.last_candle.to_dict(),
            "indicators": self.indicators,
            "probabilities": self.probabilities,
            "recommendation": self.recommendation,
            "confidence": self.confidence,
            "evidence": [item.to_dict() for item in self.evidence],
            "notes": self.notes,
        }


@dataclass
class MultiTimeframeReport:
    symbol: str
    source: str
    reports: List[TimeframeReport]
    probabilities: Dict[str, float]
    recommendation: str
    confidence: float

    def to_dict(self) -> Dict[str, Any]:
        return {
            "symbol": self.symbol,
            "source": self.source,
            "probabilities": self.probabilities,
            "recommendation": self.recommendation,
            "confidence": self.confidence,
            "reports": [report.to_dict() for report in self.reports],
        }
