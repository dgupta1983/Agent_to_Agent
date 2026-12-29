#!/usr/bin/env python3
"""Replay saved games in your browser:  python3 view.py"""
import json
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, urlparse

HERE = Path(__file__).resolve().parent
RUNS = HERE / "runs"


def load(path):
    lines = path.read_text().splitlines(keepends=True)
    # the last line can be half-written while a game is running
    events = [json.loads(x) for x in lines if x.endswith("\n")]
    done = bool(events) and events[-1]["type"] == "end"
    return {"events": events, "done": done,
            "stopped": not done and time.time() - path.stat().st_mtime > 600}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        url = urlparse(self.path)
        games = {p.name: p for p in sorted(RUNS.glob("*.jsonl"), reverse=True)}
        if url.path == "/":
            return self.reply((HERE / "viewer.html").read_bytes(), "text/html; charset=utf-8")
        if url.path == "/api/games":
            return self.reply(json.dumps(list(games)).encode())
        if url.path == "/api/game":
            path = games.get(parse_qs(url.query).get("name", [""])[0])
            if path:
                return self.reply(json.dumps(load(path)).encode())
        self.send_error(404)

    def reply(self, body, kind="application/json"):
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def serve(game="", open_browser=True, port=8766):
    """Start the viewer in the background, only reachable from this computer."""
    try:
        server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    except OSError:  # port busy: let the system pick a free one
        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}/" + (f"?game={quote(game)}" if game else "")
    print(f"Viewer: {url}", flush=True)
    if open_browser:
        webbrowser.open(url)


def wait():
    print("Press Ctrl+C to close the viewer.", flush=True)
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print()


if __name__ == "__main__":
    serve(open_browser="--no-open" not in sys.argv)
    wait()
