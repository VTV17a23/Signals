from __future__ import annotations

import argparse
import json
import sys
from typing import Iterable, List

from cryptosignal_lab.analyzer import AnalysisEngine
from cryptosignal_lab.models import MultiTimeframeReport, TimeframeReport


LABELS = {
    "STRONG_LONG": "Уверенный LONG",
    "LONG": "LONG",
    "WEAK_LONG": "Слабый LONG",
    "WAIT": "Ждать / нейтрально",
    "WEAK_SHORT": "Слабый SHORT",
    "SHORT": "SHORT",
    "STRONG_SHORT": "Уверенный SHORT",
}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="cryptosignal-lab", description="Local crypto futures TA scanner.")
    subparsers = parser.add_subparsers(dest="command")

    analyze = subparsers.add_parser("analyze", help="Analyze one symbol on one or more timeframes.")
    analyze.add_argument("--symbol", default="BTCUSDT", help="Symbol, e.g. BTCUSDT or BTC/USDT.")
    analyze.add_argument("--timeframes", nargs="+", default=["15m", "1h", "4h"], help="Intervals: 5m 15m 1h 4h 1d ...")
    analyze.add_argument("--source", default="bitunix", choices=["bitunix"], help="Market data source.")
    analyze.add_argument("--limit", type=int, default=200, help="Candles per timeframe. Bitunix max is 200.")
    analyze.add_argument("--kline-type", default="LAST_PRICE", choices=["LAST_PRICE", "MARK_PRICE"], help="Bitunix kline type.")
    analyze.add_argument("--timeout", type=float, default=12.0, help="HTTP timeout in seconds.")
    analyze.add_argument("--sample", action="store_true", help="Use generated offline candles instead of network data.")
    analyze.add_argument("--allow-sample-fallback", action="store_true", help="Fallback to sample candles if Bitunix request fails.")
    analyze.add_argument("--format", choices=["text", "json"], default="text", help="Output format.")

    return parser


def main(argv: Iterable[str] | None = None) -> int:
    configure_output_encoding()
    parser = build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)

    if args.command is None:
        args = parser.parse_args(["analyze"])

    if args.command == "analyze":
        engine = AnalysisEngine(
            source=args.source,
            limit=args.limit,
            kline_type=args.kline_type,
            timeout=args.timeout,
            sample=args.sample,
            allow_sample_fallback=args.allow_sample_fallback,
        )
        try:
            report = engine.analyze(args.symbol, args.timeframes)
        except Exception as exc:
            print(f"Ошибка анализа: {exc}", file=sys.stderr)
            print("Подсказка: для проверки без сети запусти с флагом --sample.", file=sys.stderr)
            return 2

        if args.format == "json":
            print(json.dumps(report.to_dict(), ensure_ascii=False, indent=2))
        else:
            print_text_report(report)
        return 0

    parser.print_help()
    return 1


def configure_output_encoding() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")


def print_text_report(report: MultiTimeframeReport) -> None:
    probs = report.probabilities
    print(f"\n{report.symbol} | source={report.source}")
    print(f"Итог: {LABELS.get(report.recommendation, report.recommendation)}")
    print(f"Вероятности: LONG {probs['long']:.2f}% / SHORT {probs['short']:.2f}% / NEUTRAL {probs['neutral']:.2f}%")
    print(f"Уверенность: {report.confidence:.2f}\n")

    for timeframe_report in report.reports:
        print_timeframe_report(timeframe_report)


def print_timeframe_report(report: TimeframeReport) -> None:
    probs = report.probabilities
    candle = report.last_candle
    print(f"[{report.timeframe}] close={candle.close:.6g} candles={report.candle_count} source={report.source}")
    print(f"  Сигнал: {LABELS.get(report.recommendation, report.recommendation)}")
    print(f"  LONG {probs['long']:.2f}% / SHORT {probs['short']:.2f}% / NEUTRAL {probs['neutral']:.2f}%")

    important = select_top_evidence(report)
    for item in important:
        prefix = "+" if item.direction > 0 else "-" if item.direction < 0 else "0"
        print(f"  {prefix} {item.message}")

    for note in report.notes:
        print(f"  ! {note}")
    print("")


def select_top_evidence(report: TimeframeReport, limit: int = 7):
    bullish = [item for item in report.evidence if item.direction > 0][:3]
    bearish = [item for item in report.evidence if item.direction < 0][:3]
    neutral = [item for item in report.evidence if item.direction == 0][:1]
    selected = bullish + bearish + neutral
    return sorted(selected, key=lambda item: abs(item.signed_score), reverse=True)[:limit]


if __name__ == "__main__":
    raise SystemExit(main())
