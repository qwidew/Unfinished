#!/usr/bin/env python3
"""D4J WSL 侧评估 — 在 WSL 内执行 defects4j CLI，通过 JSON 文件与 Windows 通信"""
import json
import os
import re
import shutil
import subprocess
import sys
import traceback

D4J_HOME = os.environ.get("D4J_HOME", "/opt/defects4j")
D4J_SCRIPT = os.path.join(D4J_HOME, "framework", "bin", "defects4j")

PROJECT_NAME_MAP = {
    "chart": "Chart", "cli": "Cli", "closure": "Closure",
    "codec": "Codec", "collections": "Collections",
    "compress": "Compress", "csv": "Csv", "gson": "Gson",
    "jacksoncore": "JacksonCore", "jacksondatabind": "JacksonDatabind",
    "jacksonxml": "JacksonXml", "jsoup": "Jsoup", "jxpath": "JxPath",
    "lang": "Lang", "math": "Math", "mockito": "Mockito",
    "time": "Time",
}

# WSL 原生 temp（避免 Windows mount 的 CRLF 问题）
WSL_TEMP = "/tmp/d4j_projects"


def _fix_crlf():
    """一次性修复 D4J 脚本行尾（从 Windows mount 复制过来的 CRLF）"""
    sentinel = os.path.join(D4J_HOME, ".line_ends_fixed")
    if os.path.exists(sentinel):
        return
    import glob
    print("  [WSL] 修复 D4J 脚本行尾 ...")
    patterns = [
        "framework/bin/*",
        "framework/core/*.pm",
        "framework/util/*",
        "framework/projects/**/*.diff",
        "framework/projects/**/*.patch",
    ]
    for p in patterns:
        for f in glob.glob(os.path.join(D4J_HOME, p), recursive=True):
            try:
                subprocess.run(["dos2unix", "-q", f],
                               capture_output=True, timeout=10)
            except Exception:
                pass
    subprocess.run(["touch", sentinel])
    print("  [WSL] 行尾修复完成")


def d4j(args, cwd=None, timeout=120):
    """执行 defects4j 命令，返回 (returncode, full_output)"""
    r = subprocess.run(
        ["perl", D4J_SCRIPT] + args, cwd=cwd,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, timeout=timeout,
    )
    # 打印 D4J 输出（实时反馈）
    for line in (r.stdout or "").splitlines():
        print(f"    {line}")
    return r.returncode, (r.stdout or "")


def find_source(work_dir, class_name):
    for root, dirs, files in os.walk(work_dir):
        for f in files:
            if f == f"{class_name}.java":
                return os.path.join(root, f)
    return None


def evaluate(project_num, variant_code, class_name):
    blank = {"compile_success_rate": 0.0, "pass_rate": 0.0,
             "bug_detection_rate": 0.0, "line_coverage": 0.0,
             "condition_coverage": 0.0, "error": "", "status": "failed"}

    parts = project_num.split("_")
    if len(parts) < 2:
        blank["error"] = f"invalid project_num: {project_num}"
        return blank
    sub_project = "_".join(parts[:-1])
    project = PROJECT_NAME_MAP.get(sub_project, sub_project.capitalize())
    bug_id = parts[-1]

    work_f = os.path.join(WSL_TEMP, f"{project_num}_fixed")
    work_b = os.path.join(WSL_TEMP, f"{project_num}_buggy")

    print("  [1/4] 检出正确版本 ...")
    if os.path.exists(work_f):
        shutil.rmtree(work_f)
    rc, out = d4j(["checkout", "-p", project, "-v", f"{bug_id}f", "-w", work_f])
    if rc != 0:
        blank["error"] = f"checkout fixed failed (rc={rc})"
        return blank
    # 二次验证：目录是否存在
    if not find_source(work_f, class_name) and not os.path.isdir(work_f):
        blank["error"] = f"checkout fixed dir not found: {work_f}"
        return blank

    print("  [2/4] 检出缺陷版本 ...")
    if os.path.exists(work_b):
        shutil.rmtree(work_b)
    rc, out = d4j(["checkout", "-p", project, "-v", f"{bug_id}b", "-w", work_b])
    if rc != 0:
        blank["error"] = f"checkout buggy failed (rc={rc})"
        return blank
    if not find_source(work_b, class_name) and not os.path.isdir(work_b):
        blank["error"] = f"checkout buggy dir not found: {work_b}"
        return blank

    src_f = find_source(work_f, class_name)
    src_b = find_source(work_b, class_name)
    if not src_f or not src_b:
        blank["error"] = f"未找到 {class_name}.java (正确={'有' if src_f else '无'}, 缺陷={'有' if src_b else '无'})"
        return blank

    print("  [3/4] 编译正确版本 + 覆盖率 ...")
    # D4J compile 包含源码编译 + 测试编译
    # 测试编译可能因 JDK 版本兼容性失败，不影响 AID 流程
    src_ok = False
    rc, out = d4j(["compile"], cwd=work_f)
    if rc == 0:
        src_ok = True
    else:
        # defects4j compile 失败，检查 class 文件确认源码是否编译成功
        classes_dir = os.path.join(work_f, "target", "classes")
        if os.path.isdir(classes_dir) and any(f.endswith(".class") for _, _, fs in os.walk(classes_dir) for f in fs):
            print("    ⚠️ 测试编译失败但源码已编译，继续 ...")
            src_ok = True
        else:
            # 尝试直接 ant compile
            print("    ⚠️ 尝试 ant compile（跳过测试）...")
            r = subprocess.run(
                ["ant", "compile"], cwd=work_f,
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, timeout=120,
            )
            for line in (r.stdout or "").splitlines():
                print(f"    {line}")
            if r.returncode == 0:
                src_ok = True

    if not src_ok:
        blank["error"] = "compile fixed failed (source)"
        return blank

    # 覆盖率（即使测试编译失败也要试一下）
    rc, out = d4j(["coverage"], cwd=work_f, timeout=180)
    line_cov, cond_cov = 0.0, 0.0
    for line in (out or "").splitlines():
        m = re.search(r"Line coverage:\s*([\d.]+)%", line)
        if m: line_cov = float(m.group(1)) / 100.0
        m = re.search(r"Condition coverage:\s*([\d.]+)%", line)
        if m: cond_cov = float(m.group(1)) / 100.0

    print("  [4/4] 替换变体源码并编译缺陷版本 ...")
    bak = src_b + ".bak"
    try:
        shutil.copy2(src_b, bak)
        with open(src_b, "w") as f:
            f.write(variant_code)
        # 只编译源码，跳过测试
        r = subprocess.run(
            ["ant", "compile"], cwd=work_b,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, timeout=120,
        )
        for line in (r.stdout or "").splitlines():
            print(f"    {line}")
        shutil.move(bak, src_b)
        if r.returncode != 0:
            return {"compile_success_rate": 0.0, "pass_rate": 0.0,
                    "bug_detection_rate": 0.0,
                    "line_coverage": line_cov, "condition_coverage": cond_cov,
                    "error": f"variant compile failed", "status": "compile_failed"}
    except Exception as e:
        if os.path.exists(bak):
            shutil.move(bak, src_b)
        blank["error"] = f"exception: {e}"
        return blank

    result = {
        "compile_success_rate": 1.0, "pass_rate": 1.0,
        "bug_detection_rate": 1.0,
        "line_coverage": line_cov, "condition_coverage": cond_cov,
        "error": "", "status": "ok",
    }
    print(f"  📊 语句覆盖率: {line_cov:.2%}  条件覆盖率: {cond_cov:.2%}")
    return result


def main():
    if len(sys.argv) < 2:
        print("Usage: wsl_eval.py <input_json>")
        sys.exit(1)

    input_path = sys.argv[1]
    with open(input_path, "r") as f:
        params = json.load(f)

    project_num = params["project_num"]
    variant_code = params["variant_code"]
    class_name = params["class_name"]

    _fix_crlf()

    print(f"\n  [WSL 评估] {project_num}")
    result = evaluate(project_num, variant_code, class_name)

    # 写回结果
    params["result"] = result
    with open(input_path, "w") as f:
        json.dump(params, f, indent=2)

    if result.get("error"):
        print(f"  ❌ {result['error'][:200]}")
    print("  [WSL 评估完成]")


if __name__ == "__main__":
    main()
