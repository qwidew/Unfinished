#!/usr/bin/env python3
"""AID-D4J Web 服务器"""
import json, os, sys, threading, time, traceback, mimetypes
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from . import data_loader, pipeline

HOST, PORT = "0.0.0.0", 8081
STATIC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
_runs, _stop_events, _lock = {}, {}, threading.Lock()
_run_counter = 0


class _TeeStream:
    def __init__(self, log, orig):
        self._log, self._orig, self._buf = log, orig, []
    def write(self, text):
        self._orig.write(text)
        self._buf.append(text)
        if "\n" in text:
            for l in "".join(self._buf).splitlines(keepends=False):
                if l.strip():
                    self._log(l.strip())
            self._buf = []
    def flush(self):
        self._orig.flush()


class Handler(BaseHTTPRequestHandler):
    def _json(self, data, status=200):
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())

    def _body(self):
        n = int(self.headers.get("Content-Length", 0))
        return json.loads(self.rfile.read(n).decode()) if n else {}

    def do_GET(self):
        p = urlparse(self.path).path.rstrip("/") or "/"
        if p == "/api/problems":
            self._json(data_loader.list_problems())
        elif p.startswith("/api/runs"):
            rid = p.split("/")[-1] if p.count("/") > 2 else None
            with _lock:
                if rid: self._json(_runs.get(rid, {"error": "not found"}))
                else: self._json(sorted(_runs.values(), key=lambda r: r.get("started_at",""), reverse=True))
        else:
            fpath = os.path.join(STATIC_DIR, p.lstrip("/") or "index.html")
            if os.path.isfile(fpath):
                ct, _ = mimetypes.guess_type(fpath)
                self.send_response(200)
                self.send_header("Content-Type", ct or "text/html")
                self.end_headers()
                with open(fpath, "rb") as f:
                    self.wfile.write(f.read())
            else:
                self._json({"error":"not found"}, 404)

    def do_POST(self):
        global _run_counter
        p = urlparse(self.path).path.rstrip("/") or "/"
        body = self._body()

        if p == "/api/run":
            bug = body.get("bug","").strip()
            k = int(body.get("k", 4))
            n = int(body.get("inputs", 20))
            if not bug or not data_loader.load_problem(bug):
                self._json({"error": "bug not found"}, 400); return
            with _lock:
                _run_counter += 1
                rid = f"d4j-{_run_counter:04d}"
                _runs[rid] = {"run_id": rid, "problem": bug, "status": "pending",
                              "k": k, "n_inputs": n, "started_at": time.strftime("%H:%M:%S"),
                              "elapsed": None, "log": [], "result": None}
            t = threading.Thread(target=_run, args=(rid, bug, k, n), daemon=True)
            t.start()
            self._json({"run_id": rid, "status": "started"})
        else:
            self._json({"error": "not found"}, 404)

    def log_message(self, *a): pass


def _run(run_id, bug, k, n):
    start = time.time()
    _stop_events[run_id] = threading.Event()
    def log(msg):
        with _lock:
            if run_id in _runs: _runs[run_id]["log"].append(msg)
    try:
        log(f"🚀 开始 {bug} (k={k})")
        with _lock:
            if run_id in _runs: _runs[run_id]["status"] = "running"
        old = sys.stdout
        sys.stdout = _TeeStream(log, old)
        result = pipeline.run_d4j(bug, k=k, n_inputs=n)
        sys.stdout.flush()
        sys.stdout = old
        with _lock:
            if run_id in _runs:
                _runs[run_id].update({"status": "completed" if result else "failed",
                                       "result": result, "elapsed": round(time.time()-start, 1)})
        log(f"✅ 完成 {round(time.time()-start, 1)}s")
    except Exception as e:
        traceback.print_exc()
        log(f"❌ {e}")
        with _lock:
            if run_id in _runs: _runs[run_id]["status"] = "error"
    finally:
        _stop_events.pop(run_id, None)


def run_server(port=PORT):
    HTTPServer((HOST, port), Handler).serve_forever()


if __name__ == "__main__":
    import argparse
    a = argparse.ArgumentParser()
    a.add_argument("--port", type=int, default=PORT)
    HTTPServer((HOST, a.parse_args().port), Handler).serve_forever()
