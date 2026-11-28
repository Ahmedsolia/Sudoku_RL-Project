"""Web demo server (Stage 5). Run:  python app/web_server.py   then open http://localhost:8000

Python standard library only: serves web/ (the approved UI design) and a small JSON API backed by src/web_api.py.
"""

from __future__ import annotations

import argparse
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.web_api import Api  # noqa: E402

WEB = ROOT / "web"
TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8",
         ".json": "application/json", ".png": "image/png", ".svg": "image/svg+xml", ".ico": "image/x-icon"}
API: Api


class Handler(BaseHTTPRequestHandler):
    """Routes: /api/* (JSON) and static files from web/."""

    def log_message(self, fmt: str, *args: object) -> None:  # keep the console quiet
        pass

    def _send(self, code: int, body: bytes, ctype: str) -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, obj: object, code: int = 200) -> None:
        self._send(code, json.dumps(obj, allow_nan=False, default=float).encode("utf-8"), "application/json")

    def do_GET(self) -> None:  # noqa: N802
        url = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(url.query).items()}
        try:
            if url.path == "/api/init":
                return self._json(API.init())
            if url.path == "/api/curves":
                return self._json(API.curves(int(q.get("board", 1))))
            if url.path == "/api/game":
                return self._json(API.game(int(q.get("board", 1)), q.get("algo", "qlearning"), q.get("mode", "before"), int(q.get("seed", 0))))
            if url.path == "/api/train/status":
                return self._json(API.training_status())
        except Exception as exc:  # report to the page instead of a blank 500
            return self._json({"error": f"{type(exc).__name__}: {exc}"}, 500)
        rel = "index.html" if url.path in ("", "/") else url.path.lstrip("/")
        f = (WEB / rel).resolve()
        if WEB.resolve() not in f.parents and f != WEB.resolve() or not f.is_file():
            return self._send(404, b"not found", "text/plain")
        self._send(200, f.read_bytes(), TYPES.get(f.suffix, "application/octet-stream"))

    def do_POST(self) -> None:  # noqa: N802
        url = urlparse(self.path)
        n = int(self.headers.get("Content-Length", 0) or 0)
        body = json.loads(self.rfile.read(n) or b"{}")
        if url.path == "/api/train":
            return self._json(API.start_training(int(body["board"]), str(body["algo"]), int(body.get("seed", 0)), float(body.get("scale", 1.0))))
        self._send(404, b"not found", "text/plain")


def main() -> None:
    """Start the server."""
    global API
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--results", default=str(ROOT / "experiments" / "results"))
    args = ap.parse_args()
    API = Api(args.results)
    srv = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    print(f"Smart Dice Board Game demo: http://localhost:{args.port}   (Ctrl+C to stop)", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("stopped")


if __name__ == "__main__":
    main()
