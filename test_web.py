import json
import threading
import unittest
from http.server import ThreadingHTTPServer
from urllib.request import urlopen

from cryptosignal_lab.web import CryptoSignalWebHandler


class WebApiTest(unittest.TestCase):
    def setUp(self) -> None:
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), CryptoSignalWebHandler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base_url = f"http://127.0.0.1:{self.server.server_port}"

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)

    def get_json(self, path: str):
        with urlopen(f"{self.base_url}{path}", timeout=10) as response:
            return json.loads(response.read().decode("utf-8"))

    def test_health(self) -> None:
        payload = self.get_json("/api/health")
        self.assertTrue(payload["ok"])

    def test_sample_analyze(self) -> None:
        payload = self.get_json("/api/analyze?symbol=BTCUSDT&timeframes=1h&sample=true")
        self.assertEqual(payload["symbol"], "BTCUSDT")
        self.assertEqual(payload["source"], "sample")
        self.assertEqual(len(payload["reports"]), 1)
        self.assertIn("probabilities", payload)


if __name__ == "__main__":
    unittest.main()
