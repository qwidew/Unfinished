"""AID 三步流水线编排"""
import os
import time
from typing import Optional

from .config import MAX_VARIANTS, MAX_INPUTS
from .data_loader import load_problem
from .variants import generate_variants
from .inputs import generate_inputs
from .differential import differential_testing
from .evaluation import evaluate_test_cases
from .eval_five import evaluate_five_metrics


def run_aid(
    problem_name: str,
    k: int = MAX_VARIANTS,
    n_inputs: int = MAX_INPUTS,
) -> Optional[dict]:
    """对单个问题运行完整 AID 流水线。

    流程：
      1. 加载问题数据（PUT, spec, test cases）
      2. PUT-guided 程序变体生成 + Te 过滤
      3. Generator-based 输入生成
      4. Diversity-first 差分测试
      5. 评估指标

    Args:
        problem_name: 问题名（如 "gcd"）
        k: 程序变体数量
        n_inputs: 测试输入数量

    Returns:
        包含所有中间结果和最终指标的 dict，加载失败返回 None。
    """
    print(f"\n{'#'*70}")
    print(f"# AID 流水线: {problem_name}")
    print(f"# 参数: k={k}, n_inputs={n_inputs}")
    print(f"{'#'*70}")

    ts = time.strftime("%Y%m%d-%H%M%S")

    # Step 0: 加载数据
    print(f"\n{'─'*50}")
    print("[Step 0] 加载问题数据")
    print(f"{'─'*50}")
    problem = load_problem(problem_name)
    if problem is None:
        print(f"❌ 无法加载问题 '{problem_name}'")
        return None

    print(f"  问题: {problem['name']}")
    print(f"  类: {problem['class_name']}")
    print(f"  测试用例数: {len(problem['test_cases'])}")
    print(f"  规约摘要: {problem['spec_summary'][:80]}...")

    # Step 1: 程序变体生成
    print(f"\n{'─'*50}")
    print("[Step 1] PUT-guided 程序变体生成")
    print(f"{'─'*50}")
    passed_variants, all_variants = generate_variants(
        put_code=problem["put_code"],
        class_name=problem["class_name"],
        method_name=problem["name"],
        spec_summary=problem["spec_summary"],
        test_cases=problem["test_cases"],
        k=k,
    )

    if not passed_variants:
        print("  ❌ 未生成通过过滤的程序变体，流水线终止")
        return _make_result(problem, ts, "no_variants")

    # Step 2: 输入生成
    print(f"\n{'─'*50}")
    print("[Step 2] Generator-based 输入生成")
    print(f"{'─'*50}")
    test_inputs = generate_inputs(
        spec_summary=problem["spec_summary"],
        func_signature=problem["func_signature"],
        count=n_inputs,
    )

    if not test_inputs:
        print("  ⚠️  未生成合法输入，使用已有测试用例作为输入")
        test_inputs = [tc[0] for tc in problem["test_cases"]]

    # Step 3: 差分测试
    print(f"\n{'─'*50}")
    print("[Step 3] Diversity-first 差分测试")
    print(f"{'─'*50}")
    test_cases, diffs, put_outputs, variant_outputs = differential_testing(
        put_code=problem["put_code"],
        correct_code=problem["correct_code"],
        class_name=problem["class_name"],
        method_name=problem["name"],
        variants=passed_variants,
        test_inputs=test_inputs,
    )

    if not test_cases:
        print("  ⚠️  差分测试未生成测试用例")
        return _make_result(problem, ts, "no_test_cases",
                           passed_variants, all_variants, test_inputs,
                           test_cases, diffs, put_outputs, variant_outputs)

    # Step 4: 评估（原指标）
    print(f"\n{'─'*50}")
    print("[Step 4] 评估（原 Precision/Recall/F1）")
    print(f"{'─'*50}")
    metrics = evaluate_test_cases(
        test_cases=test_cases,
        correct_code=problem["correct_code"],
        put_code=problem["put_code"],
        class_name=problem["class_name"],
        method_name=problem["name"],
    )

    # Step 5: 五维评估（新 5 指标）
    print(f"\n{'─'*50}")
    print("[Step 5] 五维评估")
    print(f"{'─'*50}")
    five_metrics = evaluate_five_metrics(
        test_cases=test_cases,
        put_code=problem["put_code"],
        correct_code=problem["correct_code"],
        class_name=problem["class_name"],
        method_name=problem["name"],
        func_signature=problem["func_signature"],
    )

    # 汇总结果
    result = _make_result(problem, ts, "completed",
                         passed_variants, all_variants, test_inputs,
                         test_cases, diffs, put_outputs, variant_outputs,
                         metrics, five_metrics)

    _print_summary(result)
    return result


def _make_result(problem, ts, status, passed_variants=None, all_variants=None,
                test_inputs=None, test_cases=None, diffs=None,
                put_outputs=None, variant_outputs=None, metrics=None,
                five_metrics=None):
    """构造结果字典"""
    return {
        "problem": problem["name"],
        "class_name": problem["class_name"],
        "timestamp": ts,
        "status": status,
        "n_passed_variants": len(passed_variants) if passed_variants else 0,
        "n_all_variants": len(all_variants) if all_variants else 0,
        "n_inputs": len(test_inputs) if test_inputs else 0,
        "n_test_cases": len(test_cases) if test_cases else 0,
        "metrics": metrics or {"precision": 0, "recall": 0, "f1": 0},
        "five_metrics": five_metrics or {"compile_success_rate": 0, "pass_rate": 0,
                                         "bug_detection_rate": 0,
                                         "line_coverage": 0, "branch_coverage": 0},
        "passed_variants": passed_variants or [],
        "all_variants": all_variants or [],
        "test_inputs": test_inputs or [],
        "test_cases": test_cases or [],
        "diffs": diffs or [],
        "put_outputs": put_outputs or [],
        "variant_outputs": variant_outputs or [],
    }


def run_aid_batch(problem_names: list[str], k=MAX_VARIANTS, n_inputs=MAX_INPUTS) -> dict:
    """批量运行 AID 流水线，按 micro 平均聚合 5 指标。

    Args:
        problem_names: 问题名列表（如 ["gcd", "quicksort", ...]）
        k: 程序变体数
        n_inputs: 输入数

    Returns:
        {"results": {name: {...}, ...}, "aggregate": {...}}
    """
    results = {}
    fives = []

    for i, pname in enumerate(problem_names, 1):
        print(f"\n{'='*70}")
        print(f"# [{i}/{len(problem_names)}] {pname}")
        print(f"{'='*70}")
        r = run_aid(pname, k=k, n_inputs=n_inputs)
        results[pname] = r
        if r and r.get("five_metrics"):
            fives.append(r["five_metrics"])
        print()

    # micro 平均
    n = len(fives)
    if n == 0:
        agg = {"compile_success_rate": 0, "pass_rate": 0,
               "bug_detection_rate": 0, "line_coverage": 0, "branch_coverage": 0}
    else:
        agg = {
            "compile_success_rate": round(sum(f["compile_success_rate"] for f in fives) / n, 4),
            "pass_rate":          round(sum(f["pass_rate"]          for f in fives) / n, 4),
            "bug_detection_rate": round(sum(f["bug_detection_rate"] for f in fives) / n, 4),
            "line_coverage":      round(sum(f["line_coverage"]      for f in fives) / n, 4),
            "branch_coverage":    round(sum(f["branch_coverage"]    for f in fives) / n, 4),
        }
        # BDR: 至少检出 bug 的问题数 / 总问题数
        detected = sum(1 for f in fives if f["bug_detection_rate"] > 0)
        print(f"  缺陷检出: {detected}/{n} 个问题")

    print(f"\n{'#'*70}")
    print(f"# 批量汇总 (micro avg, n={n})")
    print(f"{'#'*70}")
    print(f"  编译成功率:     {agg['compile_success_rate']:.2%}")
    print(f"  通过率:         {agg['pass_rate']:.2%}")
    print(f"  缺陷检测率:     {agg['bug_detection_rate']:.0%}")
    print(f"  语句覆盖率:     {agg['line_coverage']:.2%}")
    print(f"  分支覆盖率:     {agg['branch_coverage']:.2%}")
    print(f"{'#'*70}\n")

    return {"results": results, "aggregate": agg}


def _print_summary(result: dict):
    """打印结果摘要"""
    print(f"\n{'#'*70}")
    print(f"# 结果汇总: {result['problem']} [{result['status']}]")
    print(f"{'#'*70}")
    print(f"  变体: 生成 {result['n_all_variants']}, 通过过滤 {result['n_passed_variants']}")
    print(f"  输入: 生成 {result['n_inputs']}")
    print(f"  测试用例: {result['n_test_cases']}")
    m = result["metrics"]
    if m:
        print(f"  [原指标] Precision: {m['precision']:.2%}, "
              f"Recall: {m['recall']:.2%}, F1: {m['f1']:.2%}")
    f5 = result.get("five_metrics", {})
    if f5 and any(v for k, v in f5.items() if isinstance(v, float)):
        print(f"  [新五维] 编译成功率: {f5.get('compile_success_rate', 0):.2%}, "
              f"通过率: {f5.get('pass_rate', 0):.2%}")
        print(f"           缺陷检测率: {f5.get('bug_detection_rate', 0):.0%}, "
              f"语句覆盖率: {f5.get('line_coverage', 0):.2%}, "
              f"分支覆盖率: {f5.get('branch_coverage', 0):.2%}")
    print(f"{'#'*70}\n")
