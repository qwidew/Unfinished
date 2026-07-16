"""D4J 评估指标（论文 §4.3）

  TP: 测试预言正确 且 PUT 输出 ≠ 正确输出
  FP: 测试预言错误

  Precision = TP / (TP + FP)
  Recall    = TP / 总测试用例
  F1        = 2*TP / (2*TP + FP)
"""
import os
from typing import Any

from .config import BASE_DIR, TEMP_DIR
from .differential import _wsl_run_only


def _vs(a, b):
    if a == b:
        return True
    try:
        af, bf = float(a), float(b)
        return abs(af - bf) < 1e-4
    except (ValueError, TypeError):
        return False


WSL_DISTRO = "Ubuntu"


def evaluate_test_cases(
    test_cases: list[tuple[list, str]],
    buggy_dir: str,
    correct_dir: str,
    full_class_name: str,
    class_name: str,
    method_name: str,
) -> dict:
    """评估差分测试生成的测试用例。

    Args:
        test_cases: [(input, predicted_oracle), ...]
        buggy_dir: 缺陷版本项目目录（WSL 路径）
        correct_dir: 正确版本项目目录（WSL 路径）
        full_class_name: 全限定类名
        class_name: 短类名
        method_name: 方法名

    Returns:
        {total, true_positives, false_positives, precision, recall, f1, details}
    """
    print(f"\n{'='*60}")
    print(f"  [评估] 测试用例数={len(test_cases)}")
    print(f"{'='*60}")

    if not test_cases:
        return {
            "total": 0, "true_positives": 0, "false_positives": 0,
            "precision": 0.0, "recall": 0.0, "f1": 0.0, "details": [],
        }

    inputs = [tc[0] for tc in test_cases]

    # 运行正确版本
    print("\n  运行正确版本（ground truth）...")
    correct_outputs, err = _wsl_run_only(
        correct_dir, full_class_name, class_name, method_name, inputs,
    )
    if err:
        print(f"  ❌ 正确版本运行失败: {err}")
        return {
            "total": len(test_cases), "true_positives": 0,
            "false_positives": len(test_cases),
            "precision": 0.0, "recall": 0.0, "f1": 0.0, "details": [],
        }

    # 运行缺陷版本
    print("  运行缺陷版本（PUT）...")
    put_outputs, err = _wsl_run_only(
        buggy_dir, full_class_name, class_name, method_name, inputs,
    )
    if err:
        put_outputs = [None] * len(inputs)

    true_positives = 0
    false_positives = 0
    details = []

    pass_count = 0
    bug_detecting_inputs = 0
    for idx, (inp, predicted_oracle) in enumerate(test_cases):
        correct_out = correct_outputs[idx] if idx < len(correct_outputs) else None
        put_out = put_outputs[idx] if idx < len(put_outputs) else None

        if correct_out is None and put_out is None:
            continue

        # oracle 正确性：预测值 == 正确版本输出？
        if correct_out is not None:
            oracle_correct = _vs(predicted_oracle, correct_out)
        else:
            oracle_correct = False

        if oracle_correct:
            pass_count += 1

        # 缺陷检测：PUT 行为 ≠ 正确行为
        if correct_out is not None and put_out is not None:
            detects_bug = not _vs(put_out, correct_out)
        elif correct_out is not None and put_out is None:
            detects_bug = True  # PUT 崩溃
        else:
            detects_bug = False

        is_tp = oracle_correct and detects_bug
        if is_tp:
            true_positives += 1
        else:
            false_positives += 1

        if oracle_correct and detects_bug:
            bug_detecting_inputs += 1

        tag = "TP" if is_tp else "FP"
        corr_str = correct_out or "(崩溃)"
        put_str = put_out or "(崩溃)"
        print(f"  [{tag}] 输入={inp}  预言={predicted_oracle}  "
              f"正确→{corr_str}  PUT→{put_str}")

        details.append({
            "input": inp,
            "predicted_oracle": predicted_oracle,
            "correct_oracle": correct_out,
            "put_output": put_out,
            "is_tp": is_tp,
        })

    total = len(details)
    pass_rate = round(pass_count / total, 4) if total > 0 else 0.0
    bug_detection_rate = 1.0 if bug_detecting_inputs > 0 else 0.0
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
        "pass_rate": pass_rate,
        "bug_detection_rate": bug_detection_rate,
        "bug_detecting_inputs": bug_detecting_inputs,
        "details": details,
    }

    print(f"\n  ✅ TP={true_positives}, FP={false_positives}")
    print(f"  📊 Precision={metrics['precision']:.2%}, "
          f"Recall={metrics['recall']:.2%}, F1={metrics['f1']:.2%}")
    print(f"  📊 通过率={pass_rate:.2%}, 缺陷检测率={'✅' if bug_detection_rate > 0 else '❌'}")

    return metrics
