from __future__ import annotations

import math
import random
import time
from typing import List

from cryptosignal_lab.models import Candle


INTERVAL_MS = {
    "1m": 60_000,
    "3m": 3 * 60_000,
    "5m": 5 * 60_000,
    "15m": 15 * 60_000,
    "30m": 30 * 60_000,
    "1h": 60 * 60_000,
    "2h": 2 * 60 * 60_000,
    "4h": 4 * 60 * 60_000,
    "6h": 6 * 60 * 60_000,
    "8h": 8 * 60 * 60_000,
    "12h": 12 * 60 * 60_000,
    "1d": 24 * 60 * 60_000,
    "3d": 3 * 24 * 60 * 60_000,
    "1w": 7 * 24 * 60 * 60_000,
    "1M": 30 * 24 * 60 * 60_000,
}


def sample_candles(symbol: str, interval: str, limit: int = 200) -> List[Candle]:
    """Generate deterministic candles for offline checks."""

    seed = f"{symbol.upper()}:{interval}"
    rng = random.Random(seed)
    step_ms = INTERVAL_MS.get(interval, 60 * 60_000)
    end = int(time.time() * 1000)
    start = end - limit * step_ms

    base = 50_000.0 if "BTC" in symbol.upper() else 2_500.0
    price = base
    candles: List[Candle] = []
    for index in range(limit):
        trend = index * (base * 0.00018)
        wave = math.sin(index / 9.0) * (base * 0.012)
        noise = rng.uniform(-base * 0.0025, base * 0.0025)
        target = base + trend + wave + noise

        open_price = price
        close_price = max(1.0, target)
        high = max(open_price, close_price) + rng.uniform(base * 0.0005, base * 0.004)
        low = min(open_price, close_price) - rng.uniform(base * 0.0005, base * 0.004)
        volume = abs(rng.gauss(1500, 420)) + index * 2
        quote_volume = volume * close_price
        price = close_price

        candles.append(
            Candle(
                timestamp=start + index * step_ms,
                open=open_price,
                high=high,
                low=max(0.1, low),
                close=close_price,
                volume=volume,
                quote_volume=quote_volume,
                source="sample",
            )
        )
    return candles
