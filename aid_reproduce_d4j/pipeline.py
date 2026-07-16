"""D4J 版 AID 流水线 — 完整三步

  Step 1: 变体生成 + D4J 编译校验
  Step 2: 输入生成（LLM → Python generator）
  Step 3: 差分测试（在 D4J 项目中运行 PUT + 变体）
  Step 4: 评估（Precision / Recall / F1）
"""
import json
import os
import subprocess
import tempfile
import time
from typing import Any

from .config import BASE_DIR, MAX_VARIANTS, MAX_INPUTS
from .data_loader import load_problem
from .evaluator import evaluate_d4j_metrics, to_wsl_path, WSL_DISTRO
from .llm_client import call_llm, extract_code
from .prompts import build_variant_prompt
from .inputs import generate_inputs
from .differential import differential_testing
from .evaluation import evaluate_test_cases

WSL_TEMP = "/tmp/d4j_projects"
_WSL_RUN_SCRIPT = os.path.join(BASE_DIR, "aid_reproduce_d4j", "wsl_run.py")


def _d4j_wsl_checkout(project_num, work_dir):
    """在 WSL 中执行 defects4j checkout"""
    parts = project_num.split("_")
    sub_project = "_".join(parts[:-1])
    bug_id = parts[-1]
    from .evaluator import PROJECT_NAME_MAP
    project = PROJECT_NAME_MAP.get(sub_project, sub_project.capitalize())

    fd, json_path = tempfile.mkstemp(suffix=".json", prefix="d4j_ck_")
    with os.fdopen(fd, "w") as f:
        json.dump({"project": project, "bug_id": bug_id, "work_dir": work_dir}, f)

    # 直接在 WSL 里调 defects4j checkout
    cmd = [
        "wsl.exe", "-d", WSL_DISTRO,
        "perl", "/opt/defects4j/framework/bin/defects4j",
        "checkout", "-p", project, "-v", f"{bug_id}b", "-w", work_dir,
    ]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        for line in (r.stdout or "").splitlines():
            print(f"    {line}")
        if r.returncode != 0:
            return False
        return True
    except Exception as e:
        print(f"    ❌ checkout 失败: {e}")
        return False
    finally:
        try: os.unlink(json_path)
        except OSError: pass


def run_d4j(problem_name, k=MAX_VARIANTS, n_inputs=MAX_INPUTS):
    """完整 AID-D4J 流水线"""
    print(f"\n{'#'*70}")
    print(f"# AID-D4J 流水线: {problem_name}")
    print(f"# 参数: k={k}, n_inputs={n_inputs}")
    print(f"{'#'*70}")

    ts = time.strftime("%Y%m%d-%H%M%S")

    problem = load_problem(problem_name)
    if problem is None:
        print(f"❌ 无法加载 '{problem_name}'")
        return None

    print(f"  Bug: {problem['project_num']}")
    print(f"  类: {problem['target_class']}")
    print(f"  方法: {problem['func_signature'][:80]}")
    print(f"  包: {problem['package_name']}")

    # ── Step 1: 变体生成 ──────────────────────────────────────
    print(f"\n{'─'*50}")
    print("[Step 1] PUT-guided 变体生成")
    print(f"{'─'*50}")

    sys_prompt, usr_prompt = build_variant_prompt(
        problem["spec_summary"], problem["put_code"],
        package_name=problem["package_name"],
    )

    all_variants = []
    seen_codes = set()
    passed_variants = []
    attempt = 0

    while len(passed_variants) < k and attempt < k * 3:
        attempt += 1
        print(f"\n  --- 尝试 #{attempt} ({len(passed_variants)}/{k}) ---")
        try:
            response = call_llm(sys_prompt, usr_prompt)
            variant_code = extract_code(response)
            if not variant_code:
                continue
            h = variant_code.strip()
            if h in seen_codes:
                continue
            seen_codes.add(h)
            if "package" not in variant_code:
                variant_code = f"package {problem['package_name']};\n\n{variant_code}"
            all_variants.append(variant_code)
            print(f"  📜 变体 ({len(variant_code)} chars)")

            # D4J 编译校验
            metrics = evaluate_d4j_metrics(problem_name, variant_code, problem["class_name"])
            if metrics.get("compile_success_rate", 0) > 0:
                passed_variants.append(variant_code)
                print(f"  ✅ 变体通过 (cov={metrics.get('line_coverage', 0):.0%})")
            else:
                print(f"  ❌ 变体失败")
        except Exception as e:
            print(f"  ❌ {e}")

    print(f"\n 📊 结果: 生成 {len(all_variants)} 个变体，通过 {len(passed_variants)} 个")

    if not passed_variants:
        return _make_result(problem, ts, "no_variants", all_variants=all_variants)

    # ── Step 2: 输入生成 ──────────────────────────────────────
    print(f"\n{'─'*50}")
    print("[Step 2] Generator-based 输入生成")
    print(f"{'─'*50}")
    test_inputs = generate_inputs(
        spec_summary=problem["spec_summary"],
        func_signature=problem["func_signature"],
        count=n_inputs,
    )

    if not test_inputs:
        print("  ⚠️  未生成输入，跳过差分测试")
        return _make_result(problem, ts, "no_inputs",
                            passed_variants=passed_variants, all_variants=all_variants)

    # ── Step 3: 差分测试 ──────────────────────────────────────
    print(f"\n{'─'*50}")
    print("[Step 3] Diversity-first 差分测试")
    print(f"{'─'*50}")

    buggy_dir = f"{WSL_TEMP}/{problem_name}_buggy"
    fixed_dir = f"{WSL_TEMP}/{problem_name}_fixed"

    # 确保 WSL 里已检出（evaluate_d4j_metrics 可能已检出，也可能在 temp 目录）
    # 如果目录不存在，在这里检出
    check_buggy = subprocess.run(
        ["wsl.exe", "-d", WSL_DISTRO, "test", "-d", buggy_dir],
        capture_output=True, timeout=10,
    )
    if check_buggy.returncode != 0:
        print("  检出缺陷版本 ...")
        subprocess.run([
            "wsl.exe", "-d", WSL_DISTRO,
            "perl", "/opt/defects4j/framework/bin/defects4j",
            "checkout", "-p",
            problem_name.rsplit("_", 1)[0].capitalize(),
            "-v", f"{problem_name.rsplit('_', 1)[1]}b",
            "-w", buggy_dir,
        ], capture_output=True, timeout=300)

    check_fixed = subprocess.run(
        ["wsl.exe", "-d", WSL_DISTRO, "test", "-d", fixed_dir],
        capture_output=True, timeout=10,
    )
    if check_fixed.returncode != 0:
        print("  检出正确版本 ...")
        from .evaluator import PROJECT_NAME_MAP
        proj = problem_name.rsplit("_", 1)
        subp = proj[0]
        bid = proj[1]
        pname = PROJECT_NAME_MAP.get(subp, subp.capitalize())
        subprocess.run([
            "wsl.exe", "-d", WSL_DISTRO,
            "perl", "/opt/defects4j/framework/bin/defects4j",
            "checkout", "-p", pname, "-v", f"{bid}f",
            "-w", fixed_dir,
        ], capture_output=True, timeout=300)

    test_cases, diffs, put_outputs, variant_outputs = differential_testing(
        buggy_dir=buggy_dir,
        correct_dir=fixed_dir,
        full_class_name=problem["target_class"],
        class_name=problem["class_name"],
        method_name=problem["method_name"],
        variants=passed_variants,
        test_inputs=test_inputs,
    )

    if not test_cases:
        print("  ⚠️  差分测试未生成测试用例")
        return _make_result(problem, ts, "no_test_cases",
                            passed_variants=passed_variants, all_variants=all_variants,
                            test_inputs=test_inputs)

    # ── Step 4: 评估 ──────────────────────────────────────────
    print(f"\n{'─'*50}")
    print("[Step 4] 评估（Precision / Recall / F1）")
    print(f"{'─'*50}")
    eval_result = evaluate_test_cases(
        test_cases=test_cases,
        buggy_dir=buggy_dir,
        correct_dir=fixed_dir,
        full_class_name=problem["target_class"],
        class_name=problem["class_name"],
        method_name=problem["method_name"],
    )

    # ── 汇总 ──────────────────────────────────────────────────
    # 五维指标：编译成功率 + 覆盖率来自 evaluate_d4j_metrics
    # 通过率 + 缺陷检测率来自 eval_result
    cov_metrics = evaluate_d4j_metrics(problem_name, passed_variants[0], problem["class_name"])
    adjusted_metrics = {
        "compile_success_rate": cov_metrics.get("compile_success_rate", 0.0),
        "pass_rate": eval_result.get("pass_rate", 0.0),
        "bug_detection_rate": eval_result.get("bug_detection_rate", 0.0),
        "line_coverage": cov_metrics.get("line_coverage", 0.0),
        "condition_coverage": cov_metrics.get("condition_coverage", 0.0),
    }

    return _make_result(
        problem, ts, "completed",
        passed_variants=passed_variants, all_variants=all_variants,
        test_inputs=test_inputs, test_cases=test_cases,
        diffs=diffs, put_outputs=put_outputs, variant_outputs=variant_outputs,
        metrics=eval_result, five_metrics=adjusted_metrics,
    )


def _make_result(problem, ts, status,
                 passed_variants=None, all_variants=None,
                 test_inputs=None, test_cases=None, diffs=None,
                 put_outputs=None, variant_outputs=None,
                 metrics=None, five_metrics=None):
    return {
        "problem": problem["project_num"],
        "class_name": problem["class_name"],
        "full_class_name": problem["target_class"],
        "sub_project": problem["sub_project_name"],
        "timestamp": ts,
        "status": status,
        "n_passed_variants": len(passed_variants) if passed_variants else 0,
        "n_all_variants": len(all_variants) if all_variants else 0,
        "n_inputs": len(test_inputs) if test_inputs else 0,
        "n_test_cases": len(test_cases) if test_cases else 0,
        "metrics": metrics or {"precision": 0, "recall": 0, "f1": 0},
        "five_metrics": five_metrics or {"compile_success_rate": 0, "pass_rate": 0,
                                         "bug_detection_rate": 0,
                                         "line_coverage": 0, "condition_coverage": 0},
        "passed_variants": passed_variants or [],
        "all_variants": all_variants or [],
        "test_inputs": test_inputs or [],
        "test_cases": test_cases or [],
        "diffs": diffs or [],
        "put_outputs": put_outputs or [],
        "variant_outputs": variant_outputs or [],
    }
