import unittest

from cryptosignal_lab.analyzer import AnalysisEngine
from cryptosignal_lab.data.sample import sample_candles
from cryptosignal_lab.indicators import build_indicator_snapshot


class SmokeTest(unittest.TestCase):
    def test_sample_analysis_returns_probabilities(self) -> None:
        engine = AnalysisEngine(sample=True, limit=200)
        report = engine.analyze("BTCUSDT", ["1h"])

        self.assertEqual(report.symbol, "BTCUSDT")
        self.assertEqual(len(report.reports), 1)
        self.assertAlmostEqual(sum(report.probabilities.values()), 100.0, places=1)
        self.assertIn(report.recommendation, {"STRONG_LONG", "LONG", "WEAK_LONG", "WAIT", "WEAK_SHORT", "SHORT", "STRONG_SHORT"})

    def test_indicator_snapshot_has_core_values(self) -> None:
        candles = sample_candles("BTCUSDT", "1h", 200)
        snapshot = build_indicator_snapshot(candles)

        for key in ("close", "ema_9", "ema_21", "rsi_14", "macd", "atr_14", "vwap"):
            self.assertIn(key, snapshot)


if __name__ == "__main__":
    unittest.main()
