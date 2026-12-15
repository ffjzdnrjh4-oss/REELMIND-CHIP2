#!/usr/bin/env python3
"""REELMIND LIVE server: serves the panel and streams real events (Server-Sent Events).
    python3 live/server.py [--port 8765] [--host 127.0.0.1]
Endpoints: /  (panel)   /api/manifest   /api/events?since=<seq>   /stream (SSE)   /api/health
Runs the collector in a background thread. Standard library only."""
import argparse, json, os, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
import collector as C

HERE = C.HERE
LOCK = threading.Lock()
EVENTS = []          # every emitted revision, in order
CV = threading.Condition(LOCK)


def on_events(ev):
    if not ev: return
    with CV:
        EVENTS.extend(ev)
        CV.notify_all()


class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def _json(self, obj, code=200):
        b = json.dumps(obj, ensure_ascii=False, default=str).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers(); self.wfile.write(b)

    def do_GET(self):
        u = urlparse(self.path); q = parse_qs(u.query)
        if u.path in ("/", "/index.html"):
            b = open(os.path.join(HERE, "index.html"), "rb").read()
            self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-store"); self.send_header("Content-Length", str(len(b)))
            self.end_headers(); self.wfile.write(b)
        elif u.path == "/api/health":
            self._json({"ok": True, "events": len(EVENTS), "time": int(time.time() * 1000)})
        elif u.path == "/api/manifest":
            self._json(C.manifest())
        elif u.path == "/api/events":
            since = int(q.get("since", ["0"])[0])
            with LOCK:
                self._json({"events": EVENTS[since:], "next": len(EVENTS)})
        elif u.path == "/stream":
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream"); self.send_header("Cache-Control", "no-store")
            self.send_header("Connection", "keep-alive"); self.end_headers()
            idx = int(q.get("since", ["0"])[0])
            try:
                while True:
                    with CV:
                        while idx >= len(EVENTS):
                            if not CV.wait(timeout=10):
                                break
                        batch, idx2 = EVENTS[idx:], len(EVENTS)
                    if batch:
                        self.wfile.write(f"id: {idx2}\ndata: {json.dumps(batch, ensure_ascii=False, default=str)}\n\n".encode())
                    else:
                        self.wfile.write(b": keepalive\n\n")
                    self.wfile.flush(); idx = idx2
            except (BrokenPipeError, ConnectionResetError, OSError):
                return
        else:
            self.send_response(404); self.end_headers()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--host", default="127.0.0.1")
    a = ap.parse_args()
    threading.Thread(target=C.run, kwargs={"listeners": (on_events,)}, daemon=True).start()
    srv = ThreadingHTTPServer((a.host, a.port), H)
    srv.daemon_threads = True
    print(f"REELMIND LIVE on http://{a.host}:{a.port}/", flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()
