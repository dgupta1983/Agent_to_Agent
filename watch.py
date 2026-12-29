#!/usr/bin/env python3
"""Watch games in your browser:  python3 watch.py   (or play live: python3 farm.py --watch)"""
import json
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, urlparse

from farm import CROPS, PLOTS, START_COINS, Farm, World, describe

HERE = Path(__file__).parent
RUNS = HERE / "runs"


def load(path):
    """Rebuild every finished day of a game by replaying its logged moves through the rules."""
    lines = path.read_text().splitlines(keepends=True)
    # the last line can be half-written while a game is running
    rows = [json.loads(x) for x in lines if x.endswith("\n")]
    if not rows:
        return None
    head, moves = rows[0], rows[1:]
    farms = [Farm(p["farm"], p) for p in head["players"]]
    world = World(farms, head["days"], head["seed"])
    slots = {f.name: [None] * PLOTS for f in farms}  # keeps each plant in the same spot
    frames, matches = [], True
    n = len(farms)
    for i in range(0, len(moves) - n + 1, n):
        turn = {m["farm"]: m for m in moves[i:i + n]}
        prices, reservoir = dict(world.prices), world.reservoir
        before = {id(p): p["left"] for f in farms for p in f.plots}
        results = world.step({name: m["action"] for name, m in turn.items()})
        shown = []
        for f in farms:
            m, r, spots = turn[f.name], results[f.name], slots[f.name]
            matches = matches and f.coins == m["coins"]
            known = {id(p) for p in spots if p}
            for p in f.plots:
                if id(p) not in known:
                    spots[spots.index(None)] = p
            alive = {id(p) for p in f.plots}
            plots, used = [], 0
            for p in spots:
                if not p:
                    plots.append(None)
                    continue
                total = CROPS[p["crop"]]["days"]
                watered = p["left"] < before.get(id(p), total)
                used += watered
                plots.append({"crop": p["crop"], "left": p["left"], "total": total,
                              "watered": watered, "new": id(p) not in before,
                              "harvested": id(p) not in alive})
            slots[f.name] = [p if p and id(p) in alive else None for p in spots]
            a = m["action"]
            shown.append({"coins": f.coins, "barn": dict(f.barn), "plots": plots,
                          "asked": a["water"], "drew": r["drew"], "used": used,
                          "did": describe(r), "message": a["message"][:200],
                          "thinking": a["thinking"], "error": m["error"]})
        frames.append({"day": world.day - 1, "prices": prices, "reservoir_before": reservoir,
                       "reservoir": world.reservoir, "farms": shown})
    done = len(frames) >= head["days"]
    return {"name": path.name, "days": head["days"], "seed": head["seed"],
            "capacity": world.capacity, "start_reservoir": world.capacity // 2,
            "start_coins": START_COINS, "plots": PLOTS,
            "crops": {c: v["price"] for c, v in CROPS.items()},
            "players": [{"farm": p["farm"], "label": p["label"]} for p in head["players"]],
            "frames": frames, "done": done, "matches": matches,
            "stopped": not done and time.time() - path.stat().st_mtime > 600}


def replay_html(path):
    """One self-contained web page with the game inside, to share or show in a notebook."""
    data = json.dumps(load(Path(path))).replace("<", "\\u003c")
    page = (HERE / "viewer.html").read_text()
    return page.replace("<script>", f"<script>window.GAME={data};</script>\n<script>", 1)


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
                try:
                    return self.reply(json.dumps(load(path)).encode())
                except Exception as e:
                    return self.reply(json.dumps({"broken": f"{type(e).__name__}: {e}"}).encode())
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


def serve(game="", open_browser=True, port=8765):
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
    import sys
    serve(open_browser="--no-open" not in sys.argv)
    wait()
