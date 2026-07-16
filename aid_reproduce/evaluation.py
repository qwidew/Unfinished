"""评估指标（论文 §4.3）

  TP: 测试预言正确 且 PUT 输出 ≠ 正确输出（成功识别缺陷）
  FP: 测试预言错误 或 输入非法（虚假警报）

  Precision = TP / (TP + FP)  — "黄金指标"
  Recall    = TP / (总缺陷数)
  F1        = 2*TP / (2*TP + FP)
"""
import json
import re
from typing import Any

from .java_runner import compile_java, run_java_method
from .config import TEMP_DIR


def evaluate_test_cases(
    test_cases: list[tuple[list, str]],
    correct_code: str,
    put_code: str,
    class_name: str,
    method_name: str,
) -> dict:
    """评估生成的测试用例。

    Args:
        test_cases: [(input, predicted_oracle), ...]
        correct_code: 正确实现的 Java 源码（ground truth f）
        put_code: PUT 的 Java 源码
        class_name: 类名
        method_name: 方法名

    Returns:
        {
            "total": N,
            "true_positives": N,
            "false_positives": N,
            "precision": float,
            "recall": float,
            "f1": float,
            "details": [(input, predicted_oracle, correct_oracle, put_output, is_tp), ...]
        }
    """
    print(f"\n{'='*60}")
    print(f"  [评估] 测试用例数={len(test_cases)}")
    print(f"{'='*60}")

    if not test_cases:
        return {
            "total": 0, "true_positives": 0, "false_positives": 0,
            "precision": 0.0, "recall": 0.0, "f1": 0.0, "details": [],
        }

    # 编译正确版本和 PUT
    import time
    ts = int(time.time())
    import os
    corr_dir = os.path.join(TEMP_DIR, f"correct_{class_name}_{ts}")
    put_dir = os.path.join(TEMP_DIR, f"put_eval_{class_name}_{ts}")

    # 强制统一为 java_programs 包（correct_java_programs 包名会导致 ClassNotFoundException）
    corr_src = re.sub(r'package\s+[\w.]+;', 'package java_programs;', correct_code)
    put_src = re.sub(r'package\s+[\w.]+;', 'package java_programs;', put_code)
    corr_ok = compile_java(corr_src, class_name, corr_dir)
    put_ok = compile_java(put_src, class_name, put_dir)

    if not corr_ok or not put_ok:
        print("  ❌ 编译失败: correct=" + ("Y" if corr_ok else "N") +
              ", put=" + ("Y" if put_ok else "N"))
        return {
            "total": len(test_cases), "true_positives": 0, "false_positives": len(test_cases),
            "precision": 0.0, "recall": 0.0, "f1": 0.0, "details": [],
        }

    full_class = f"java_programs.{class_name}"
    true_positives = 0
    false_positives = 0
    details = []

    for inp, predicted_oracle in test_cases:
        # 获取 ground truth（正确程序输出）← f(in)
        correct_output = run_java_method(full_class, method_name, inp, extra_cp=corr_dir)
        # 获取 PUT 输出
        put_output = run_java_method(full_class, method_name, inp, extra_cp=put_dir)

        if correct_output is None and put_output is None:
            # 双方都执行失败 → 不是有效测试
            continue

        # oracle 正确性：预测值 == 正确版本输出？
        if correct_output is not None:
            oracle_correct = (predicted_oracle == correct_output)
        else:
            # 正确版本也崩溃了，无法验证 oracle → 算 False
            oracle_correct = False

        # 缺陷检测：PUT 行为 ≠ 正确行为（含 PUT 崩溃）
        if correct_output is not None and put_output is not None:
            detects_bug = (put_output != correct_output)
        elif correct_output is not None and put_output is None:
            detects_bug = True  # PUT 崩溃但正确版正常 → 明确缺陷
        else:
            detects_bug = False  # 正确版崩溃 → 无法判断

        if oracle_correct and detects_bug:
            # Tc: f(in)=out AND PUT(in)≠f(in) → 正确识别缺陷
            true_positives += 1
            is_tp = True
        else:
            # Tw/Till: 预言错误或 PUT 行为正确
            false_positives += 1
            is_tp = False

        # 打印每个测试用例的结果
        tag = "TP" if is_tp else "FP"
        corr_str = correct_output or "(崩溃)"
        put_str = put_output or "(崩溃)"
        print(f"  [{tag}] 输入={inp}  预言={predicted_oracle}  "
              f"正确→{corr_str}  PUT→{put_str}")

        details.append({
            "input": inp,
            "predicted_oracle": predicted_oracle,
            "correct_oracle": correct_output,
            "put_output": put_output,
            "is_tp": is_tp,
        })

    total = len(details)
    precision = true_positives / (true_positives + false_positives) if (true_positives + false_positives) > 0 else 0.0
    recall = true_positives / total if total > 0 else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0.0

    metrics = {
        "total": total,
        "true_positives": true_positives,
        "false_positives": false_positives,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
        "details": details,
    }

    print(f"  ✅ TP={true_positives}, FP={false_positives}")
    print(f"  📊 Precision={metrics['precision']:.2%}, "
          f"Recall={metrics['recall']:.2%}, F1={metrics['f1']:.2%}")

    return metrics
