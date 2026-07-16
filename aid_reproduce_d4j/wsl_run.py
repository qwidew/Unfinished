#!/usr/bin/env python3
"""D4J WSL 侧方法运行器 — 编译变体 + 运行方法，支持批量"""
import json
import os
import shutil
import subprocess
import sys

D4J_HOME = os.environ.get("D4J_HOME", "/opt/defects4j")
D4J_SCRIPT = os.path.join(D4J_HOME, "framework", "bin", "defects4j")
RUNNER_SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "D4JRunner.java")

_RUNNER_COMPILED = False


def d4j_export(prop, work_dir):
    r = subprocess.run(
        ["perl", D4J_SCRIPT, "export", "-p", prop, "-w", work_dir],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=30,
    )
    return r.stdout.strip()


def find_source(work_dir, class_name):
    for root, dirs, files in os.walk(work_dir):
        for f in files:
            if f == f"{class_name}.java":
                return os.path.join(root, f)
    return None


def compile_variant(work_dir, variant_code, class_name):
    """将变体编译进 D4J 项目，返回 (成功?, 日志)"""
    src = find_source(work_dir, class_name)
    if not src:
        return False, "找不到源文件"
    bak = src + ".bak"
    try:
        shutil.copy2(src, bak)
        with open(src, "w") as f:
            f.write(variant_code)
        r = subprocess.run(
            ["ant", "compile"], cwd=work_dir,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=120,
        )
        shutil.move(bak, src)
        return r.returncode == 0, (r.stdout or "")
    except Exception as e:
        if os.path.exists(bak):
            shutil.move(bak, src)
        return False, str(e)


def get_classpath(work_dir):
    cp = d4j_export("cp.test", work_dir)
    if not cp:
        cp = d4j_export("cp.compile", work_dir)
    if not cp:
        classes = os.path.join(work_dir, "target", "classes")
        if os.path.isdir(classes):
            cp = classes
    return cp


def ensure_runner(runner_dir):
    global _RUNNER_COMPILED
    if _RUNNER_COMPILED:
        return True
    os.makedirs(runner_dir, exist_ok=True)
    cls_file = os.path.join(runner_dir, "D4JRunner.class")
    if os.path.exists(cls_file) and os.path.getmtime(cls_file) >= os.path.getmtime(RUNNER_SRC):
        _RUNNER_COMPILED = True
        return True
    r = subprocess.run(
        ["javac", "-d", runner_dir, RUNNER_SRC],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=30,
    )
    if r.returncode != 0:
        print(f"  [WSL] D4JRunner 编译失败:\n{r.stdout}", file=sys.stderr)
        return False
    _RUNNER_COMPILED = True
    return True


def run_method(full_classpath, full_class_name, method_name, inp):
    args_json = json.dumps(inp)
    try:
        r = subprocess.run(
            ["java", "-cp", full_classpath,
             "D4JRunner", full_class_name, method_name, args_json],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=30,
        )
        if r.returncode != 0:
            err = r.stderr.strip()[:200] if r.stderr.strip() else "no output"
            return None, err
        return r.stdout.strip(), None
    except subprocess.TimeoutExpired:
        return None, "timeout"
    except Exception as e:
        return None, str(e)


def main():
    if len(sys.argv) < 2:
        print("Usage: wsl_run.py <input_json>", file=sys.stderr)
        sys.exit(1)

    with open(sys.argv[1], "r") as f:
        params = json.load(f)

    project_dir = params["project_dir"]
    class_name = params["class_name"]
    full_class_name = params["full_class_name"]
    method_name = params["method_name"]
    inputs = params.get("inputs", [])
    # 支持单变体模式 + 批量模式
    variant_code = params.get("variant_code")
    variants = params.get("variants", [])

    if variant_code:
        variants = [{"code": variant_code, "name": "variant"}]

    if not variants:
        # 没有变体要编译，直接运行（用于 PUT/正确版本）
        cp = get_classpath(project_dir)
        if not cp:
            params["result"] = {"error": "cannot determine classpath", "outputs": []}
            write_and_exit(sys.argv[1], params)

        runner_dir = os.path.join(project_dir, "runner")
        if not ensure_runner(runner_dir):
            params["result"] = {"error": "D4JRunner compile failed", "outputs": []}
            write_and_exit(sys.argv[1], params)

        full_cp = f"{runner_dir}:{cp}"
        outputs = []
        for inp in inputs:
            out, err = run_method(full_cp, full_class_name, method_name, inp)
            outputs.append({"input": inp, "output": out, "error": err})

        params["result"] = {"error": "", "outputs": outputs, "variants_compiled": []}
        write_and_exit(sys.argv[1], params)
        return

    # 批量编译模式：对每个变体编译 + 运行
    cp = get_classpath(project_dir)
    runner_dir = os.path.join(project_dir, "runner")
    if not ensure_runner(runner_dir):
        params["result"] = {"error": "D4JRunner compile failed", "outputs": []}
        write_and_exit(sys.argv[1], params)

    variants_compiled = []
    all_outputs = []

    for v in variants:
        code = v["code"]
        name = v.get("name", "variant")
        print(f"  编译变体 {name} ...")
        ok, log = compile_variant(project_dir, code, class_name)
        if not ok:
            print(f"    ❌ 编译失败")
            variants_compiled.append({"name": name, "compiled": False})
            continue
        print(f"    ✅ 编译成功")
        variants_compiled.append({"name": name, "compiled": True})

        # 运行输入
        full_cp = f"{runner_dir}:{cp}"
        outputs = []
        for inp in inputs:
            out, err = run_method(full_cp, full_class_name, method_name, inp)
            outputs.append({"input": inp, "output": out, "error": err})
        all_outputs.append({"name": name, "outputs": outputs})

    params["result"] = {
        "error": "",
        "all_outputs": all_outputs,
        "variants_compiled": variants_compiled,
    }
    write_and_exit(sys.argv[1], params)


def write_and_exit(path, params):
    with open(path, "w") as f:
        json.dump(params, f, indent=2)
    sys.exit(0)


if __name__ == "__main__":
    main()
