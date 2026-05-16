from __future__ import annotations

import json
from typing import Any, Dict, List, Optional
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from cryptosignal_lab.models import Candle


class BitunixError(RuntimeError):
    """Raised when the Bitunix public API returns an unusable response."""


class BitunixFuturesClient:
    """Small public Bitunix Futures REST client.

    Endpoint used:
    GET https://fapi.bitunix.com/api/v1/futures/market/kline
    """

    BASE_URL = "https://fapi.bitunix.com"
    KLINE_PATH = "/api/v1/futures/market/kline"

    def __init__(self, timeout: float = 12.0) -> None:
        self.timeout = timeout

    def fetch_ohlcv(
        self,
        symbol: str,
        interval: str,
        limit: int = 200,
        kline_type: str = "LAST_PRICE",
        start_time: Optional[int] = None,
        end_time: Optional[int] = None,
    ) -> List[Candle]:
        normalized_symbol = normalize_symbol(symbol)
        params: Dict[str, Any] = {
            "symbol": normalized_symbol,
            "interval": interval,
            "limit": min(max(int(limit), 1), 200),
            "type": kline_type,
        }
        if start_time is not None:
            params["startTime"] = int(start_time)
        if end_time is not None:
            params["endTime"] = int(end_time)

        url = f"{self.BASE_URL}{self.KLINE_PATH}?{urlencode(params)}"
        request = Request(url, headers={"User-Agent": "cryptosignal-lab/0.1"})
        with urlopen(request, timeout=self.timeout) as response:
            payload = json.loads(response.read().decode("utf-8"))

        if int(payload.get("code", -1)) != 0:
            raise BitunixError(f"Bitunix error: {payload.get('msg', payload)}")

        rows = payload.get("data")
        if not isinstance(rows, list):
            raise BitunixError("Bitunix response does not contain a data list.")

        candles = [_parse_kline(row, source="bitunix") for row in rows]
        candles.sort(key=lambda candle: candle.timestamp)
        return candles


def normalize_symbol(symbol: str) -> str:
    return symbol.replace("/", "").replace("-", "").replace("_", "").upper()


def _float_value(row: Dict[str, Any], *keys: str, default: float = 0.0) -> float:
    for key in keys:
        value = row.get(key)
        if value is not None:
            return float(value)
    return default


def _parse_kline(row: Dict[str, Any], source: str) -> Candle:
    timestamp = int(row.get("time") or row.get("ts") or row.get("timestamp"))
    if timestamp < 10_000_000_000:
        timestamp *= 1000

    return Candle(
        timestamp=timestamp,
        open=_float_value(row, "open", "o"),
        high=_float_value(row, "high", "h"),
        low=_float_value(row, "low", "l"),
        close=_float_value(row, "close", "c"),
        volume=_float_value(row, "baseVol", "volume", "vol", "b"),
        quote_volume=_float_value(row, "quoteVol", "q", default=0.0),
        source=source,
    )
