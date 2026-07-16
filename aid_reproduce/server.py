#!/usr/bin/env python3
"""AID Web 控制台 — 后端服务器

启动:
  python -m aid_reproduce.server [--port 8080]

静态文件位于 static/（index.html / style.css / app.js）
"""
import json
import os
import sys
import threading
import time
import traceback
import io
import mimetypes
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, unquote

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from . import data_loader, pipeline

HOST = "0.0.0.0"
PORT = 8080

# 静态文件目录
STATIC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")

# 内存运行记录 & 停止控制
_runs: dict[str, dict] = {}
_run_counter = 0
_stop_events: dict[str, threading.Event] = {}
_lock = threading.Lock()


class AIDHandler(BaseHTTPRequestHandler):

    def log_message(self, format, *args):
        pass

    def _send_json(self, data, status=200):
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(json.dumps(data, ensure_ascii=False, default=str).encode("utf-8"))

    def _send_file(self, filepath):
        ext = os.path.splitext(filepath)[1]
        ct = mimetypes.types_map.get(ext, "application/octet-stream")
        try:
            with open(filepath, "rb") as f:
                data = f.read()
            self.send_response(200)
            self.send_header("Content-Type", f"{ct}; charset=utf-8" if ct.startswith("text/") else ct)
            self.end_headers()
            self.wfile.write(data)
        except FileNotFoundError:
            self._send_error("Not Found", 404)

    def _send_error(self, msg, status=400):
        self._send_json({"error": msg}, status)

    def _read_body(self):
        length = int(self.headers.get("Content-Length", 0))
        if length == 0:
            return {}
        return json.loads(self.rfile.read(length).decode("utf-8"))

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/") or "/"

        # --- 静态文件 ---
        if path == "/":
            self._send_file(os.path.join(STATIC_DIR, "index.html"))
            return
        if path.startswith("/static/"):
            self._send_file(os.path.join(STATIC_DIR, path[len("/static/"):]))
            return
        # JS 和 CSS 的快捷路径
        if path == "/style.css":
            self._send_file(os.path.join(STATIC_DIR, "style.css"))
            return
        if path == "/app.js":
            self._send_file(os.path.join(STATIC_DIR, "app.js"))
            return

        # --- API ---
        if path == "/api/problems":
            problems = data_loader.list_problems()
            items = []
            for p in problems:
                prob = data_loader.load_problem(p)
                if prob:
                    items.append({
                        "name": prob["name"],
                        "class": prob["class_name"],
                        "test_count": len(prob["test_cases"]),
                        "summary": prob["spec_summary"][:120],
                    })
            self._send_json(items)

        elif path.startswith("/api/problems/"):
            pname = unquote(path[len("/api/problems/"):])
            prob = data_loader.load_problem(pname)
            if prob is None:
                self._send_error(f"问题 '{pname}' 不存在", 404)
            else:
                self._send_json({
                    "name": prob["name"],
                    "class_name": prob["class_name"],
                    "test_count": len(prob["test_cases"]),
                    "summary": prob["spec_summary"],
                })

        elif path == "/api/runs":
            with _lock:
                summary = []
                for rid, rdata in sorted(_runs.items()):
                    summary.append({
                        "run_id": rid,
                        "problem": rdata.get("problem"),
                        "status": rdata.get("status"),
                        "started_at": rdata.get("started_at", ""),
                    })
            self._send_json(summary[-50:])

        elif path.startswith("/api/runs/"):
            parts = path[len("/api/runs/"):].split("/")
            rid = parts[0]
            with _lock:
                rdata = _runs.get(rid)
            if rdata is None:
                self._send_error("run_id 不存在", 404)
                return
            self._send_json({
                "run_id": rid,
                "problem": rdata.get("problem"),
                "status": rdata.get("status"),
                "k": rdata.get("k"),
                "n_inputs": rdata.get("n_inputs"),
                "started_at": rdata.get("started_at"),
                "elapsed": rdata.get("elapsed"),
                "log": rdata.get("log", []),
                "result": rdata.get("result"),
            })

        else:
            self._send_error("Not Found", 404)

    def do_POST(self):
        global _run_counter
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/") or "/"

        if path == "/api/run":
            body = self._read_body()
            prob_name = body.get("problem", "").strip()
            k = int(body.get("k", 4))
            n_inputs = int(body.get("inputs", 20))
            output_path = body.get("output_path", "") or None

            if not prob_name:
                self._send_error("请指定 problem 名称")
                return
            prob = data_loader.load_problem(prob_name)
            if prob is None:
                self._send_error(f"问题 '{prob_name}' 不存在")
                return

            with _lock:
                _run_counter += 1
                run_id = f"run-{_run_counter:04d}"
                _runs[run_id] = {
                    "run_id": run_id,
                    "problem": prob_name,
                    "status": "pending",
                    "k": k,
                    "n_inputs": n_inputs,
                    "output_path": output_path,
                    "started_at": time.strftime("%H:%M:%S"),
                    "elapsed": None,
                    "log": [],
                    "result": None,
                }

            t = threading.Thread(target=_run_pipeline, args=(run_id, prob_name, k, n_inputs),
                                 kwargs={"output_path": output_path}, daemon=True)
            t.start()
            self._send_json({"run_id": run_id, "status": "started"})

        elif path == "/api/run-all":
            body = self._read_body()
            k = int(body.get("k", 4))
            n_inputs = int(body.get("inputs", 20))
            output_path = body.get("output_path", "") or None
            problems = data_loader.list_problems()

            with _lock:
                _run_counter += 1
                run_id = f"run-{_run_counter:04d}"
                _runs[run_id] = {
                    "run_id": run_id,
                    "problem": "__all__",
                    "display_problem": "⚡ 全跑",
                    "status": "pending",
                    "k": k,
                    "n_inputs": n_inputs,
                    "output_path": output_path,
                    "started_at": time.strftime("%H:%M:%S"),
                    "elapsed": None,
                    "log": [],
                    "result": None,
                }

            t = threading.Thread(target=_run_all_pipeline, args=(run_id, k, n_inputs),
                                 kwargs={"output_path": output_path}, daemon=True)
            t.start()
            self._send_json({"run_id": run_id, "status": "started", "problem_count": len(problems)})

        elif path.startswith("/api/stop/"):
            rid = path[len("/api/stop/"):]
            with _lock:
                se = _stop_events.get(rid)
                if se:
                    se.set()
                    if rid in _runs:
                        _runs[rid]["status"] = "stopping"
                        _runs[rid]["log"].append("🛑 正在停止...")
            self._send_json({"run_id": rid, "status": "stopping"})

        else:
            self._send_error("Not Found", 404)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()


class _TeeStream(io.StringIO):
    """同时写入原始 stdout 和 run log 的流"""
    def __init__(self, log_func, original_stdout):
        super().__init__()
        self._log = log_func
        self._orig = original_stdout
        self._buf = []

    def write(self, s):
        self._orig.write(s)
        self._buf.append(s)
        # 遇到换行符时 flush 到 log
        if s.endswith("\n"):
            line = "".join(self._buf).rstrip("\n")
            if line.strip():
                self._log(line.strip())
            self._buf = []

    def flush(self):
        self._orig.flush()
        # flush 剩余内容
        if self._buf:
            line = "".join(self._buf).rstrip("\n")
            if line.strip():
                self._log(line.strip())
            self._buf = []


def _check_stop(run_id: str):
    """检查是否收到停止信号，收到则抛出异常"""
    with _lock:
        se = _stop_events.get(run_id)
        if se and se.is_set():
            raise KeyboardInterrupt("🛑 用户停止")


def _run_pipeline(run_id: str, prob_name: str, k: int, n_inputs: int, output_path=None):
    """后台运行 AID 流水线"""
    _start_time = time.time()
    _stop_events[run_id] = threading.Event()

    def log(msg):
        with _lock:
            if run_id in _runs:
                _runs[run_id]["log"].append(msg)
    try:
        _check_stop(run_id)
        log(f"🚀 开始运行 {prob_name} (k={k}, inputs={n_inputs})")
        with _lock:
            if run_id in _runs:
                _runs[run_id]["status"] = "running"

        _check_stop(run_id)
        old_stdout = sys.stdout
        sys.stdout = _TeeStream(log, old_stdout)

        _check_stop(run_id)
        result = pipeline.run_aid(prob_name, k=k, n_inputs=n_inputs)

        sys.stdout.flush()
        sys.stdout = old_stdout

        elapsed = time.time() - _start_time

        with _lock:
            if run_id in _runs:
                _runs[run_id]["status"] = "completed" if (result and result["test_cases"]) else "no_results"
                _runs[run_id]["result"] = result
                _runs[run_id]["elapsed"] = round(elapsed, 1)

        if output_path and result:
            save_single_result(result, output_path)
            log(f"💾 结果已保存到 {output_path}")

        log(f"✅ 完成，耗时 {elapsed:.1f}s")

    except KeyboardInterrupt:
        log("🛑 已停止")
        with _lock:
            if run_id in _runs:
                _runs[run_id]["status"] = "stopped"
    except Exception as e:
        traceback.print_exc()
        log(f"❌ 错误: {e}")
        with _lock:
            if run_id in _runs:
                _runs[run_id]["status"] = "error"
    finally:
        _stop_events.pop(run_id, None)


def save_single_result(result: dict, output_path: str):
    """保存单个问题的结果到 JSON（追加/合并模式）"""
    prob = result.get("problem", "unknown")
    entry = {
        "problem": prob,
        "class_name": result.get("class_name"),
        "status": result.get("status"),
        "five_metrics": result.get("five_metrics"),
        "metrics": result.get("metrics"),
        "n_passed_variants": result.get("n_passed_variants", 0),
        "n_all_variants": result.get("n_all_variants", 0),
        "n_inputs": result.get("n_inputs", 0),
        "n_test_cases": result.get("n_test_cases", 0),
        "passed_variants": result.get("passed_variants", []),
        "test_cases": result.get("test_cases", []),
        "diffs": result.get("diffs", []),
    }
    # 读取已有文件，合并或追加
    existing = {}
    if os.path.exists(output_path):
        try:
            with open(output_path, "r", encoding="utf-8") as f:
                existing = json.load(f)
        except Exception:
            existing = {}
    if "problems" not in existing or "aggregate" in existing:
        # 如果文件内容是单次结果或格式不对，重置为 problems 容器
        existing = {"problems": {}}
    existing["problems"][prob] = entry
    os.makedirs(os.path.dirname(output_path) if os.path.dirname(output_path) else ".", exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(existing, f, indent=2, ensure_ascii=False, default=str)


def save_batch_results(batch: dict, output_path: str):
    """保存批量结果到 JSON（变体、测试用例、指标）"""
    out_data = {
        "aggregate": batch.get("aggregate"),
        "problems": {},
    }
    for prob in sorted(batch.get("results", {})):
        r = batch["results"][prob]
        if r is None:
            out_data["problems"][prob] = {"status": "failed"}
            continue
        out_data["problems"][prob] = {
            "status": r.get("status"),
            "five_metrics": r.get("five_metrics"),
            "metrics": r.get("metrics"),
            "n_passed_variants": r.get("n_passed_variants", 0),
            "n_all_variants": r.get("n_all_variants", 0),
            "n_inputs": r.get("n_inputs", 0),
            "n_test_cases": r.get("n_test_cases", 0),
            "passed_variants": r.get("passed_variants", []),
            "test_cases": r.get("test_cases", []),
            "diffs": r.get("diffs", []),
        }
    os.makedirs(os.path.dirname(output_path) if os.path.dirname(output_path) else ".", exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(out_data, f, indent=2, ensure_ascii=False, default=str)


def _run_all_pipeline(run_id: str, k: int, n_inputs: int, output_path=None):
    """后台跑所有问题"""
    _start_time = time.time()
    _stop_events[run_id] = threading.Event()

    def log(msg):
        with _lock:
            if run_id in _runs:
                _runs[run_id]["log"].append(msg)
    try:
        _check_stop(run_id)
        problems = data_loader.list_problems()
        log(f"🚀 开始批量运行 {len(problems)} 个问题 (k={k}, inputs={n_inputs})")
        with _lock:
            if run_id in _runs:
                _runs[run_id]["status"] = "running"

        _check_stop(run_id)
        old_stdout = sys.stdout
        sys.stdout = _TeeStream(log, old_stdout)

        _check_stop(run_id)
        batch = pipeline.run_aid_batch(problems, k=k, n_inputs=n_inputs)

        sys.stdout.flush()
        sys.stdout = old_stdout

        elapsed = time.time() - _start_time

        with _lock:
            if run_id in _runs:
                _runs[run_id]["status"] = "completed"
                _runs[run_id]["result"] = batch
                _runs[run_id]["elapsed"] = round(elapsed, 1)

        # 保存结果文件
        if output_path:
            save_batch_results(batch, output_path)
            log(f"💾 结果已保存到 {output_path}")

        log(f"✅ 批量完成，耗时 {elapsed:.1f}s")

    except KeyboardInterrupt:
        log("🛑 已停止")
        with _lock:
            if run_id in _runs:
                _runs[run_id]["status"] = "stopped"
    except Exception as e:
        traceback.print_exc()
        log(f"❌ 错误: {e}")
        with _lock:
            if run_id in _runs:
                _runs[run_id]["status"] = "error"
    finally:
        _stop_events.pop(run_id, None)


def main():
    import argparse
    parser = argparse.ArgumentParser(description="AID Web 控制台")
    parser.add_argument("--port", type=int, default=PORT, help=f"端口（默认 {PORT}）")
    args = parser.parse_args()

    server = HTTPServer((HOST, args.port), AIDHandler)
    print(f"🌐 AID Console → http://localhost:{args.port}")
    print("   按 Ctrl+C 停止")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n已停止")
        server.server_close()


if __name__ == "__main__":
    main()
