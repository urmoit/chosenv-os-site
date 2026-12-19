#!/usr/bin/env python3
"""Live server for working on the site: build, serve, rebuild on every change,
and reload the open browser tabs.

Watches project.json, site-pages/, blog/, assets/, docs/, os/ and scripts/.
A change rebuilds the site into build/live/ (a failed build keeps serving the
last good one and prints why), then every open page reloads itself through a
small script added to HTML responses only, never to the built files.

Usage:  python scripts/serve.py [--port 8000]
"""
from __future__ import annotations

import argparse
import functools
import http.server
import subprocess
import sys
import threading
import time
from pathlib import Path

SITE = Path(__file__).resolve().parents[1]
OUT = SITE / "build" / "live"
WATCH = ["project.json", "site-pages", "blog", "assets", "docs", "os", "scripts"]
BUILD_TIMEOUT = 300
RELOAD = b"""<script>(function () {
  var es = new EventSource('/__live');
  es.onmessage = function (e) { if (e.data === 'reload') location.reload(); };
})();</script>"""

state = {"version": 0}
cond = threading.Condition()


def snapshot() -> dict[str, float]:
    seen: dict[str, float] = {}
    for name in WATCH:
        p = SITE / name
        files = [p] if p.is_file() else (f for f in p.rglob("*") if f.is_file() and "__pycache__" not in f.parts)
        for f in files:
            try:
                seen[str(f)] = f.stat().st_mtime
            except OSError:
                pass
    return seen


def build() -> bool:
    started = time.monotonic()
    r = subprocess.run([sys.executable, str(SITE / "scripts" / "build.py"), "--out", str(OUT), "--quiet"],
                       cwd=SITE, capture_output=True, text=True, timeout=BUILD_TIMEOUT)
    took = time.monotonic() - started
    if r.returncode != 0:
        print(f"[live] build FAILED in {took:.1f}s; still serving the last good build", flush=True)
        print(r.stderr.strip(), flush=True)
        return False
    print(f"[live] built in {took:.1f}s", flush=True)
    return True


def watch() -> None:
    last = snapshot()
    while True:
        time.sleep(1)
        now = snapshot()
        if now == last:
            continue
        time.sleep(0.3)                     # let an editor finish writing
        last = snapshot()
        if build():
            with cond:
                state["version"] += 1
                cond.notify_all()


class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):     # quiet: the build lines are what matter
        pass

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def do_GET(self):
        if self.path == "/__live":
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.end_headers()
            with cond:
                seen = state["version"]
            try:
                while True:
                    with cond:
                        cond.wait(timeout=15)
                        changed = state["version"] != seen
                        seen = state["version"]
                    self.wfile.write(b"data: reload\n\n" if changed else b": ping\n\n")
                    self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                return
        path = Path(self.translate_path(self.path.split("?", 1)[0]))
        if path.is_dir():
            if not self.path.split("?", 1)[0].endswith("/"):
                return super().do_GET()     # the stock redirect to the slash form
            path = path / "index.html"
        if path.suffix == ".html" and path.is_file():
            body = path.read_bytes()
            body = body.replace(b"</body>", RELOAD + b"</body>", 1) if b"</body>" in body else body + RELOAD
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        return super().do_GET()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--port", type=int, default=8000)
    args = ap.parse_args()
    if not build() and not (OUT / "index.html").is_file():
        return 1
    threading.Thread(target=watch, daemon=True).start()
    server = http.server.ThreadingHTTPServer(("127.0.0.1", args.port),
                                             functools.partial(Handler, directory=str(OUT)))
    server.daemon_threads = True
    print(f"[live] serving http://127.0.0.1:{args.port}/ (Ctrl+C to stop)", flush=True)
    server.serve_forever()
    return 0


if __name__ == "__main__":
    sys.exit(main())
