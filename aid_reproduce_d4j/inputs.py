"""D4J 组件②：Generator-based Input Generation（论文 §3.2）

流程同 QuixBugs 版：
  Summary + 方法签名 → LLM → Python sample_one() → subprocess → 大量输入
"""
import json
import os
import subprocess
import sys
import time
from typing import Any

from .config import MAX_INPUTS, INPUT_TIMEOUT, TEMP_DIR
from .llm_client import call_llm, extract_code
from .prompts import build_generator_prompt


def generate_inputs(
    spec_summary: str,
    func_signature: str,
    count: int = MAX_INPUTS,
) -> list[list[Any]]:
    print(f"\n{'='*60}")
    print(f"  [输入生成] 目标: {func_signature}, count={count}")
    print(f"{'='*60}")

    sys_prompt, usr_prompt = build_generator_prompt(spec_summary, func_signature)

    print(f"\n  请求 LLM 生成 input generator...")
    response = call_llm(sys_prompt, usr_prompt)
    generator_code = extract_code(response)

    if not generator_code:
        print(f"  ❌ LLM 返回空")
        return []

    print(f"  生成器代码 ({len(generator_code)} chars)")

    if "def sample_one" not in generator_code:
        print(f"  ❌ 生成器代码中无 sample_one 函数")
        return []

    inputs = _execute_generator(generator_code, count)
    print(f"  📊 生成了 {len(inputs)} 个输入")
    if inputs:
        print(f"  样例: {inputs[0]}")
    return inputs


def _execute_generator(generator_code: str, count: int) -> list[list[Any]]:
    wrapper = f"""import sys, json, random, string, math

{generator_code}

results = []
for _ in range({count}):
    try:
        inp = sample_one()
        results.append(inp)
    except Exception as e:
        pass

print(json.dumps(results))
"""

    wrapper_path = os.path.join(TEMP_DIR, f"generator_{int(time.time())}.py")
    with open(wrapper_path, "w", encoding="utf-8") as f:
        f.write(wrapper)

    try:
        result = subprocess.run(
            [sys.executable, wrapper_path],
            capture_output=True, text=True, timeout=INPUT_TIMEOUT,
        )
        if result.returncode != 0:
            print(f"  ❌ 生成器执行失败:\n{result.stderr[:500]}")
            return []

        output = result.stdout.strip()
        if not output:
            print(f"  ⚠️  生成器无输出")
            return []

        parsed = json.loads(output)
        if not isinstance(parsed, list):
            print(f"  ⚠️  输出格式非列表")
            return []

        return parsed

    except subprocess.TimeoutExpired:
        print(f"  ❌ 生成器执行超时（{INPUT_TIMEOUT}s）")
        return []
    except json.JSONDecodeError as e:
        print(f"  ❌ 解析生成器输出 JSON 失败: {e}")
        return []
    except Exception as e:
        print(f"  ❌ 生成器执行异常: {e}")
        return []
    finally:
        try:
            os.remove(wrapper_path)
        except OSError:
            pass
