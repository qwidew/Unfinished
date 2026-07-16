"""组件③：Diversity-first Differential Testing（论文 §3.3 + Algorithm 1）

核心逻辑：
  for each input in generated inputs:
    output0 = PUT(input)
    diff = {output of each variant where output != output0}
    if diff != empty:
      oracle = most_frequent(diff)
      output test case (input, oracle)
"""
import json
import os
import time
from collections import Counter
from typing import Any, Optional

from .config import TEMP_DIR
from .java_runner import compile_java, run_java_method


def differential_testing(
    put_code: str,
    correct_code: str,
    class_name: str,
    method_name: str,
    variants: list[str],
    test_inputs: list[list[Any]],
    put_compile_dir: Optional[str] = None,
) -> tuple[list[tuple], list[str], list[list], list[list]]:
    """执行多样性优先差分测试。

    Args:
        put_code: PUT 的 Java 源码
        correct_code: 正确版本的 Java 源码（用于评估 oracle 正确性）
        class_name: 类名
        method_name: 方法名
        variants: 过滤后的程序变体列表（Java 源码）
        test_inputs: 要测试的输入列表
        put_compile_dir: PUT 编译目录（为 None 则新建）

    Returns:
        (test_cases, diffs, put_outputs, variant_outputs)
        - test_cases: [(input, oracle), ...]
        - diffs: 每个 input 对应的差异性输出列表
        - put_outputs: PUT 对每个 input 的输出
        - variant_outputs: 各变体对每个 input 的输出矩阵
    """
    print(f"\n{'='*60}")
    print(f"  [差分测试] 类={class_name}, 方法={method_name}, "
          f"变体数={len(variants)}, 输入数={len(test_inputs)}")
    print(f"{'='*60}")

    # 编译 PUT
    ts = int(time.time())
    if put_compile_dir is None:
        put_compile_dir = os.path.join(TEMP_DIR, f"put_{class_name}_{ts}")
    put_ok = compile_java(put_code, class_name, put_compile_dir)
    if not put_ok:
        print(f"  ❌ PUT 编译失败")
        return [], [], [], []

    # 编译各变体
    variant_dirs = []
    for i, vcode in enumerate(variants):
        vdir = os.path.join(TEMP_DIR, f"variant_{class_name}_{i}_{ts}")
        ok = compile_java(vcode, class_name, vdir)
        if ok:
            variant_dirs.append((vcode, vdir))
        else:
            print(f"  ⚠️  变体 #{i} 编译失败，跳过")

    print(f"  ✅ 成功编译 {len(variant_dirs)}/{len(variants)} 个变体")

    if not variant_dirs:
        print(f"  ❌ 无可用变体")
        return [], [], [], []

    # Algorithm 1
    test_cases = []
    all_diffs = []
    all_put_outputs = []
    all_variant_outputs = []

    full_class = f"java_programs.{class_name}"

    for idx, inp in enumerate(test_inputs):
        if (idx + 1) % 10 == 0:
            print(f"  处理输入 ({idx + 1}/{len(test_inputs)})...")

        # line 4: output0 ← PUT(input)
        output0 = run_java_method(full_class, method_name, inp, extra_cp=put_compile_dir)
        all_put_outputs.append(output0)

        # lines 5-9: 遍历变体，收集与 PUT 不一致的输出
        diff_outputs = []
        var_outputs_for_input = []
        for vcode, vdir in variant_dirs:
            vout = run_java_method(full_class, method_name, inp, extra_cp=vdir)
            var_outputs_for_input.append(vout)
            if vout is None:
                continue  # 变体也挂了，不算差异
            if output0 is None or vout != output0:
                # PUT 崩溃 或 变体输出 ≠ PUT → 视为差异
                diff_outputs.append(vout)

        all_variant_outputs.append(var_outputs_for_input)

        # line 11: if diff ≠ ∅
        if diff_outputs:
            # line 12: oracle ← most frequent element in diff
            counter = Counter(diff_outputs)
            oracle = counter.most_common(1)[0][0]
            test_cases.append((inp, oracle))
            all_diffs.append(diff_outputs)
        else:
            all_diffs.append([])

    print(f"\n  📊 结果: 共生成 {len(test_cases)} 个测试用例")
    return test_cases, all_diffs, all_put_outputs, all_variant_outputs
