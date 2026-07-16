"""组件①：PUT-guided Program Generation（论文 §3.1）

流程：
  PUT + spec → LLM(审查+修复) → 修复版 Java 类 → javac 编译 → Te 过滤 → 合格变体
"""
import os
import time
from typing import Optional

from .config import MAX_VARIANTS, TEMP_DIR
from .llm_client import call_llm, extract_code
from .prompts import build_variant_prompt
from .java_runner import compile_java, run_java_method, run_test


def generate_variants(
    put_code: str,
    class_name: str,
    method_name: str,
    spec_summary: str,
    test_cases: list,
    k: int = MAX_VARIANTS,
) -> tuple[list[str], list[str]]:
    """生成 k 个程序变体，用已有测试集过滤。

    Args:
        put_code: Java 源码（buggy PUT）
        class_name: 类名
        method_name: 方法名
        spec_summary: 自然语言规约
        test_cases: 已有测试用例列表，格式 [[args...], expected]
        k: 要生成的变体数量

    Returns:
        (通过的变体列表, 所有生成的去重变体列表)
    """
    print(f"\n{'='*60}")
    print(f"  [变体生成] 目标: {class_name}.{method_name}, k={k}")
    print(f"{'='*60}")

    sys_prompt, usr_prompt = build_variant_prompt(spec_summary, put_code)

    all_variants = []  # 所有生成的变体（去重）
    seen_codes = set()  # 用于去重
    passed_variants = []  # 通过 Te 过滤的变体

    attempt = 0
    while len(passed_variants) < k and attempt < k * 3:
        attempt += 1
        print(f"\n  --- 尝试 #{attempt} (已有 {len(passed_variants)}/{k} 个通过) ---")

        try:
            response = call_llm(sys_prompt, usr_prompt)
            variant_code = extract_code(response)

            if not variant_code:
                print(f"  ⚠️  LLM 返回空内容")
                continue

            # 去重
            code_hash = variant_code.strip()
            if code_hash in seen_codes:
                print(f"  ⚠️  重复变体，跳过")
                continue
            seen_codes.add(code_hash)

            # 确保包声明
            if "package" not in variant_code:
                variant_code = f"package java_programs;\n\n{variant_code}"

            all_variants.append(variant_code)
            print(f"  📜 变体代码:\n{variant_code[:600]}{'...' if len(variant_code) > 600 else ''}")

            # 编译
            compile_dir = os.path.join(TEMP_DIR, f"variant_{class_name}_{attempt}_{int(time.time())}")
            ok = compile_java(variant_code, class_name, compile_dir)
            if not ok:
                continue

            # 用已有测试集过滤
            if test_cases:
                passed_all = True
                for tc_in, tc_expected in test_cases:
                    result = run_java_method(
                        f"java_programs.{class_name}",
                        method_name,
                        tc_in,
                        extra_cp=compile_dir,
                    )
                    if result is None:
                        print(f"  ❌ 执行异常（输入: {tc_in}）")
                        passed_all = False
                        break

                    # 比较结果和预期（浮点数用容差）
                    def _values_match(actual: str, expected) -> bool:
                        # 字符串精确匹配
                        if actual == str(expected):
                            return True
                        if not isinstance(expected, str) and actual == f'"{expected}"':
                            return True
                        # 浮点数容差比较（不同实现间浮点精度波动）
                        try:
                            actual_f = float(actual)
                            expected_f = float(expected)
                            diff = abs(actual_f - expected_f)
                            magnitude = max(1.0, abs(actual_f), abs(expected_f))
                            if diff < 1e-4 or diff / magnitude < 1e-6:
                                return True
                        except (ValueError, TypeError):
                            pass
                        return False

                    if not _values_match(result, tc_expected):
                        expected_str = f'"{tc_expected}"' if isinstance(tc_expected, str) else str(tc_expected)
                        print(f"  ❌ 输出不匹配: 输入={tc_in}, 期望={expected_str}, 实际={result}")
                        passed_all = False
                        break

                if passed_all:
                    passed_variants.append(variant_code)
                    print(f"  ✅ 通过全部 {len(test_cases)} 个测试")
                else:
                    print(f"  ❌ 未通过测试")
            else:
                # 无测试用例：不经过滤直接采用
                passed_variants.append(variant_code)
                print(f"  ✅ 无测试用例，直接采用")

        except Exception as e:
            print(f"  ❌ 异常: {e}")
            continue

    print(f"\n  📊 结果: 生成 {len(all_variants)} 个去重变体，通过过滤 {len(passed_variants)} 个")
    return passed_variants[:k], all_variants
