from __future__ import annotations

import argparse
import json
import mimetypes
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, Iterable
from urllib.parse import parse_qs, urlparse

from cryptosignal_lab.analyzer import AnalysisEngine


WEB_ROOT = Path(__file__).resolve().parent / "webui"


class CryptoSignalWebHandler(SimpleHTTPRequestHandler):
    server_version = "CryptoSignalLab/0.1"

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/api/health":
            self.send_json({"ok": True, "service": "cryptosignal-lab"})
            return
        if parsed.path == "/api/analyze":
            self.handle_analyze(parse_qs(parsed.query))
            return
        self.serve_static(parsed.path)

    def do_OPTIONS(self) -> None:
        self.send_response(HTTPStatus.NO_CONTENT)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def handle_analyze(self, query: Dict[str, list[str]]) -> None:
        try:
            symbol = get_first(query, "symbol", "BTCUSDT").upper()
            timeframes = parse_timeframes(get_first(query, "timeframes", "15m,1h,4h"))
            source = get_first(query, "source", "bitunix")
            limit = clamp_int(get_first(query, "limit", "200"), 60, 200)
            kline_type = get_first(query, "kline_type", "LAST_PRICE")
            sample = parse_bool(get_first(query, "sample", "false"))
            allow_sample_fallback = parse_bool(get_first(query, "allow_sample_fallback", "true"))

            engine = AnalysisEngine(
                source=source,
                limit=limit,
                kline_type=kline_type,
                sample=sample,
                allow_sample_fallback=allow_sample_fallback,
            )
            report = engine.analyze(symbol, timeframes)
            self.send_json(report.to_dict())
        except Exception as exc:
            self.send_json({"ok": False, "error": str(exc)}, status=HTTPStatus.INTERNAL_SERVER_ERROR)

    def serve_static(self, request_path: str) -> None:
        relative = "index.html" if request_path in ("", "/") else request_path.lstrip("/")
        candidate = (WEB_ROOT / relative).resolve()
        if not str(candidate).startswith(str(WEB_ROOT.resolve())) or not candidate.is_file():
            candidate = WEB_ROOT / "index.html"

        content_type = mimetypes.guess_type(candidate.name)[0] or "application/octet-stream"
        payload = candidate.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(payload)

    def send_json(self, payload: Dict[str, Any], status: HTTPStatus = HTTPStatus.OK) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args: object) -> None:
        print(f"{self.client_address[0]} - {format % args}")


def get_first(query: Dict[str, list[str]], key: str, default: str) -> str:
    values = query.get(key)
    if not values:
        return default
    value = values[0].strip()
    return value or default


def parse_bool(value: str) -> bool:
    return value.strip().lower() in {"1", "true", "yes", "on"}


def parse_timeframes(value: str) -> list[str]:
    timeframes = [item.strip() for item in value.replace(";", ",").split(",") if item.strip()]
    return timeframes or ["15m", "1h", "4h"]


def clamp_int(value: str, minimum: int, maximum: int) -> int:
    try:
        parsed = int(value)
    except ValueError:
        parsed = maximum
    return min(max(parsed, minimum), maximum)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="cryptosignal-lab-web", description="Run the local CryptoSignal Lab GUI.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    return parser


def main(argv: Iterable[str] | None = None) -> int:
    args = build_parser().parse_args(list(argv) if argv is not None else None)
    server = ThreadingHTTPServer((args.host, args.port), CryptoSignalWebHandler)
    print(f"CryptoSignal Lab GUI: http://{args.host}:{args.port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping CryptoSignal Lab GUI.")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
