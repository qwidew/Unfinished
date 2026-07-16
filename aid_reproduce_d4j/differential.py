"""D4J 组件③：Diversity-first Differential Testing（论文 §3.3 + Algorithm 1）

通过 WSL 桥接在 D4J 项目中运行 PUT + 变体，收集输出，找出差异。
"""
import json
import os
import subprocess
import tempfile
import time
from collections import Counter
from typing import Any

from .config import BASE_DIR, TEMP_DIR
from .evaluator import to_wsl_path, WSL_DISTRO

_WSL_RUN_SCRIPT = os.path.join(BASE_DIR, "aid_reproduce_d4j", "wsl_run.py")


def _vs(a, b):
    """比较两个字符串形式的值（浮点数容差）"""
    if a == b:
        return True
    try:
        af, bf = float(a), float(b)
        return abs(af - bf) < 1e-4
    except (ValueError, TypeError):
        return False


def _wsl_batch(project_dir, full_class_name, class_name, method_name,
               variants, inputs):
    """通过 wsl.exe 批量编译变体 + 运行方法

    Returns:
        (put_outputs, variants_outputs, compiled_flags, error)
    """
    params = {
        "project_dir": project_dir,
        "class_name": class_name,
        "full_class_name": full_class_name,
        "method_name": method_name,
        "inputs": inputs,
        "variants": [{"code": v, "name": f"v{i}"} for i, v in enumerate(variants)],
    }

    fd, json_path = tempfile.mkstemp(suffix=".json", prefix="d4j_diff_")
    with os.fdopen(fd, "w") as f:
        json.dump(params, f, indent=2)

    wsl_json = to_wsl_path(json_path)
    wsl_script = to_wsl_path(_WSL_RUN_SCRIPT)

    try:
        r = subprocess.run(
            ["wsl.exe", "-d", WSL_DISTRO, "python3", wsl_script, wsl_json],
            capture_output=True, text=True, timeout=600,
        )
        for line in (r.stdout or "").splitlines():
            print(line)
        if r.returncode != 0:
            print(f"  WSL 错误: {r.stderr[:200]}")
            return [], [], [], "wsl error"
    except subprocess.TimeoutExpired:
        return [], [], [], "timeout"

    try:
        with open(json_path, "r") as f:
            result = json.load(f).get("result", {})
    except (json.JSONDecodeError, KeyError) as e:
        return [], [], [], str(e)
    finally:
        try:
            os.unlink(json_path)
        except OSError:
            pass

    if result.get("error"):
        return [], [], [], result["error"]

    all_outputs = result.get("all_outputs", [])
    variants_compiled = result.get("variants_compiled", [])

    # 解析输出
    variants_outputs = []
    compiled = []
    for vo in all_outputs:
        variants_outputs.append([o.get("output") for o in vo.get("outputs", [])])
    for vc in variants_compiled:
        compiled.append(vc.get("compiled", False))

    return variants_outputs, compiled, result.get("error", "")


def _wsl_run_only(project_dir, full_class_name, class_name, method_name, inputs):
    """在 WSL 中运行方法（不编译变体，用于 PUT/正确版本）"""
    params = {
        "project_dir": project_dir,
        "class_name": class_name,
        "full_class_name": full_class_name,
        "method_name": method_name,
        "inputs": inputs,
    }

    fd, json_path = tempfile.mkstemp(suffix=".json", prefix="d4j_run_")
    with os.fdopen(fd, "w") as f:
        json.dump(params, f, indent=2)

    wsl_json = to_wsl_path(json_path)
    wsl_script = to_wsl_path(_WSL_RUN_SCRIPT)

    try:
        r = subprocess.run(
            ["wsl.exe", "-d", WSL_DISTRO, "python3", wsl_script, wsl_json],
            capture_output=True, text=True, timeout=300,
        )
        for line in (r.stdout or "").splitlines():
            print(line)
    except subprocess.TimeoutExpired:
        try: os.unlink(json_path)
        except OSError: pass
        return [], "timeout"

    try:
        with open(json_path, "r") as f:
            result = json.load(f).get("result", {})
        outputs = [o.get("output") for o in result.get("outputs", [])]
        err = result.get("error", "")
        return outputs, err
    except (json.JSONDecodeError, KeyError) as e:
        return [], str(e)
    finally:
        try: os.unlink(json_path)
        except OSError: pass


def differential_testing(
    buggy_dir: str,
    correct_dir: str,
    full_class_name: str,
    class_name: str,
    method_name: str,
    variants: list[str],
    test_inputs: list[list[Any]],
) -> tuple[list[tuple], list[str], list[str], list[list[str]]]:
    """多样性优先差分测试（D4J 版）

    Args:
        buggy_dir: D4J 缺陷版本项目目录（WSL 路径）
        correct_dir: D4J 正确版本项目目录（WSL 路径）
        full_class_name: 完整类名（如 org.apache.commons.lang3.StringUtils）
        class_name: 短类名
        method_name: 方法名
        variants: 变体源码列表
        test_inputs: 测试输入列表

    Returns:
        (test_cases, diffs, put_outputs, variant_outputs)
    """
    print(f"\n{'='*60}")
    print(f"  [差分测试] 类={full_class_name}, 方法={method_name}, "
          f"变体={len(variants)}, 输入={len(test_inputs)}")
    print(f"{'='*60}")

    if not test_inputs:
        print("  ❌ 无测试输入")
        return [], [], [], []

    if not variants:
        print("  ❌ 无可用的变体")
        return [], [], [], []

    # 1. 运行 PUT（缺陷版本）
    print("\n  运行 PUT（缺陷版本）...")
    put_outputs, err = _wsl_run_only(
        buggy_dir, full_class_name, class_name, method_name, test_inputs,
    )
    if err:
        print(f"  ❌ PUT 运行失败: {err}")
        return [], [], [], []
    print(f"  ✅ PUT 完成，{len(put_outputs)} 个输出")

    # 2. 编译 + 运行所有变体（批量一次 WSL 调用）
    print("\n  编译 + 运行变体 ...")
    variants_outputs, compiled, err = _wsl_batch(
        buggy_dir, full_class_name, class_name, method_name,
        variants, test_inputs,
    )
    if err:
        print(f"  ❌ 变体运行失败: {err}")
        return [], [], [], []

    ok_count = sum(1 for c in compiled if c)
    print(f"  ✅ {ok_count}/{len(variants)} 个变体编译+运行完成")

    # 如果都编译失败，提前退出
    if not variants_outputs:
        print("  ❌ 无变体编译成功")
        return [], [], [], []

    # 3. Algorithm 1: 找差异
    test_cases = []
    all_diffs = []
    all_variant_outputs = variants_outputs

    for idx, inp in enumerate(test_inputs):
        if (idx + 1) % 10 == 0:
            print(f"  处理输入 ({idx + 1}/{len(test_inputs)})...")

        put_out = put_outputs[idx] if idx < len(put_outputs) else None

        diff_outputs = []
        for vouts in variants_outputs:
            vout = vouts[idx] if idx < len(vouts) else None
            if vout is None:
                continue
            if put_out is None or not _vs(vout, put_out):
                diff_outputs.append(vout)

        if diff_outputs:
            counter = Counter(diff_outputs)
            oracle = counter.most_common(1)[0][0]
            test_cases.append((inp, oracle))
            all_diffs.append(diff_outputs)
        else:
            all_diffs.append([])

    print(f"\n  📊 结果: 共生成 {len(test_cases)} 个测试用例")
    return test_cases, all_diffs, put_outputs, all_variant_outputs
