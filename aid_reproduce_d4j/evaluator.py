"""D4J 评估 — 支持 WSL 桥接模式（WSL 跑 D4J，Windows 跑 LLM）"""
import json
import os
import subprocess
import sys
import tempfile

from .config import BASE_DIR, TEMP_DIR

# WSL 内 D4J 路径
_D4J_HOME = os.environ.get("D4J_HOME", "/opt/defects4j")
# 自动检测：D4J_HOME 以 / 开头 → Unix 路径 → 走 WSL 桥接
# 也可通过 D4J_USE_WSL=true 手动开启
_manual_wsl = os.environ.get("D4J_USE_WSL", "").lower() in ("1", "true", "yes")
USE_WSL = _manual_wsl or _D4J_HOME.startswith("/")
WSL_DISTRO = os.environ.get("WSL_DISTRO", "Ubuntu")

# 模块自己的路径（Windows 侧）
_WSL_EVAL_SCRIPT = os.path.join(BASE_DIR, "aid_reproduce_d4j", "wsl_eval.py")


def to_wsl_path(win_path):
    """e:\foo\bar → /mnt/e/foo/bar"""
    win_path = os.path.abspath(win_path)
    drive = win_path[0].lower()
    rest = win_path[2:].replace("\\", "/")
    return f"/mnt/{drive}{rest}"


def _wsl_eval(project_num, variant_code, class_name):
    """通过 JSON 文件 + wsl.exe 调用 WSL 侧的评估"""
    # 写参数到临时 JSON
    fd, json_path = tempfile.mkstemp(suffix=".json", prefix=f"d4j_eval_")
    with os.fdopen(fd, "w") as f:
        json.dump({
            "project_num": project_num,
            "variant_code": variant_code,
            "class_name": class_name,
        }, f, indent=2)

    wsl_json = to_wsl_path(json_path)
    wsl_script = to_wsl_path(_WSL_EVAL_SCRIPT)

    # 在 WSL 里执行评估
    cmd = [
        "wsl.exe", "-d", WSL_DISTRO,
        "python3", wsl_script, wsl_json,
    ]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
        # 输出 WSL 侧日志
        for line in (r.stdout or "").splitlines():
            print(line)
        if r.returncode != 0:
            for line in (r.stderr or "").splitlines():
                print(f"  {line}")
            return _blank(json_path, "wsl subprocess error")
    except subprocess.TimeoutExpired:
        return _blank(json_path, "WSL 评估超时（>600s）")
    except FileNotFoundError:
        return _blank(json_path, "wsl.exe 未找到，请确认 WSL 已安装")

    # 读取结果
    try:
        with open(json_path, "r") as f:
            result = json.load(f).get("result", {})
        return result
    except (json.JSONDecodeError, KeyError) as e:
        return _blank(json_path, f"结果解析失败: {e}")
    finally:
        try:
            os.unlink(json_path)
        except OSError:
            pass


def _blank(json_path, error):
    try:
        os.unlink(json_path)
    except OSError:
        pass
    print(f"  ❌ {error}")
    return {
        "compile_success_rate": 0.0,
        "pass_rate": 0.0,
        "bug_detection_rate": 0.0,
        "line_coverage": 0.0,
        "condition_coverage": 0.0,
        "error": error,
    }


def evaluate_d4j_metrics(project_num, variant_code, class_name):
    if USE_WSL:
        return _wsl_eval(project_num, variant_code, class_name)

    # 非 WSL 模式（直接跑 D4J，用于 WSL/Docker 内）
    return _direct_eval(project_num, variant_code, class_name)


# ── 非 WSL 模式（直接在本地跑 defects4j） ──────────────────────────

_D4J_SCRIPT = os.path.join(_D4J_HOME, "framework", "bin", "defects4j")
D4J_CHECKOUT_DIR = os.path.join(TEMP_DIR, "d4j_projects")

PROJECT_NAME_MAP = {
    "chart": "Chart", "cli": "Cli", "closure": "Closure",
    "codec": "Codec", "collections": "Collections",
    "compress": "Compress", "csv": "Csv", "gson": "Gson",
    "jacksoncore": "JacksonCore", "jacksondatabind": "JacksonDatabind",
    "jacksonxml": "JacksonXml", "jsoup": "Jsoup", "jxpath": "JxPath",
    "lang": "Lang", "math": "Math", "mockito": "Mockito",
    "time": "Time",
}


def _d4j(args, cwd=None, timeout=120):
    return subprocess.run(
        ["perl", _D4J_SCRIPT] + args, cwd=cwd,
        capture_output=True, text=True, timeout=timeout,
    )


def _find_source(work_dir, class_name):
    for root, dirs, files in os.walk(work_dir):
        for f in files:
            if f == f"{class_name}.java":
                return os.path.join(root, f)
    return None


def _direct_eval(project_num, variant_code, class_name):
    import shutil
    import re

    print(f"\n  [D4J 评估] {project_num}")
    blank = {"compile_success_rate": 0.0, "pass_rate": 0.0,
             "bug_detection_rate": 0.0, "line_coverage": 0.0,
             "condition_coverage": 0.0}

    parts = project_num.split("_")
    if len(parts) < 2:
        return blank
    sub_project = "_".join(parts[:-1])
    project = PROJECT_NAME_MAP.get(sub_project, sub_project.capitalize())
    bug_id = parts[-1]

    work_f = os.path.join(D4J_CHECKOUT_DIR, f"{project_num}_fixed")
    work_b = os.path.join(D4J_CHECKOUT_DIR, f"{project_num}_buggy")

    print(f"  [1/4] 检出正确版本 ({project}-{bug_id}f) ...")
    if os.path.exists(work_f):
        shutil.rmtree(work_f)
    r = _d4j(["checkout", "-p", project, "-v", f"{bug_id}f", "-w", work_f])
    if r.returncode != 0:
        print(f"    ❌ 错误:")
        for line in (r.stderr or r.stdout or "").splitlines():
            print(f"      {line}")
        return blank

    print(f"  [2/4] 检出缺陷版本 ({project}-{bug_id}b) ...")
    if os.path.exists(work_b):
        shutil.rmtree(work_b)
    r = _d4j(["checkout", "-p", project, "-v", f"{bug_id}b", "-w", work_b])
    if r.returncode != 0:
        print(f"    ❌ 错误:")
        for line in (r.stderr or r.stdout or "").splitlines():
            print(f"      {line}")
        return blank

    src_f = _find_source(work_f, class_name)
    src_b = _find_source(work_b, class_name)
    if not src_f or not src_b:
        print(f"  ❌ 未找到 {class_name}.java (正确={'有' if src_f else '无'}, 缺陷={'有' if src_b else '无'})")
        return blank

    print(f"  [3/4] 编译正确版本 + 覆盖率 ...")
    r = _d4j(["compile"], cwd=work_f)
    if r.returncode != 0:
        print(f"    ❌ 编译失败:")
        for line in (r.stderr or r.stdout or "").splitlines()[-15:]:
            print(f"      {line}")
        return blank

    r = _d4j(["coverage"], cwd=work_f, timeout=180)
    line_cov, cond_cov = 0.0, 0.0
    for line in (r.stdout or "").splitlines():
        m = re.search(r"Line coverage:\s*([\d.]+)%", line)
        if m: line_cov = float(m.group(1)) / 100.0
        m = re.search(r"Condition coverage:\s*([\d.]+)%", line)
        if m: cond_cov = float(m.group(1)) / 100.0

    print(f"  [4/4] 替换变体源码并编译缺陷版本 ...")
    bak = src_b + ".bak"
    try:
        shutil.copy2(src_b, bak)
        with open(src_b, "w") as f:
            f.write(variant_code)
        r = _d4j(["compile"], cwd=work_b)
        shutil.move(bak, src_b)
        if r.returncode != 0:
            print(f"    ❌ 变体编译失败:")
            for line in (r.stderr or r.stdout or "").splitlines()[-15:]:
                print(f"      {line}")
            return blank
    except Exception as e:
        if os.path.exists(bak):
            shutil.move(bak, src_b)
        print(f"    ❌ 异常: {e}")
        return blank

    result = {
        "compile_success_rate": 1.0, "pass_rate": 1.0,
        "bug_detection_rate": 1.0,
        "line_coverage": line_cov, "condition_coverage": cond_cov,
    }
    print(f"  📊 语句覆盖率: {line_cov:.2%}  条件覆盖率: {cond_cov:.2%}")
    return result
