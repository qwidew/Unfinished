"""加载 QuixBugs 数据（Desc.json + Java 源码 + JSON 测试用例）"""
import json
import os
from typing import Optional

from .config import DESC_JSON, JAVA_PROGRAMS_DIR, CORRECT_JAVA_DIR, JSON_TEST_DIR


def list_problems():
    """返回所有可用的问题名列表（从 Desc.json 读取）"""
    with open(DESC_JSON, "r", encoding="utf-8") as f:
        data = json.load(f)
    problems = []
    for item in data:
        name = item["Under_test_method"]["Method_name"]
        class_name = item["Under_test_method"]["Class_name"]
        java_file = os.path.join(JAVA_PROGRAMS_DIR, f"{class_name}.java")
        if os.path.exists(java_file):
            problems.append(name)
    return sorted(problems)


def load_problem(method_name: str) -> Optional[dict]:
    """加载一个问题的完整数据。

    返回:
        {
            "name": "gcd",
            "class_name": "GCD",
            "spec_summary": "The `gcd` method computes...",
            "put_code": "package java_programs;...",      # 有 bug 的 Java 源码
            "correct_code": "package java_programs;...",   # 正确的 Java 源码
            "test_cases": [([17, 0], 17), ...],             # 已有测试用例 Te
            "func_signature": "public static int gcd(int a, int b)",
        }
    如果找不到对应数据，返回 None。
    """
    with open(DESC_JSON, "r", encoding="utf-8") as f:
        data = json.load(f)

    # 在 Desc.json 中找到对应条目
    entry = None
    for item in data:
        um = item["Under_test_method"]
        if um["Method_name"] == method_name:
            entry = um
            break

    if entry is None:
        return None

    class_name = entry["Class_name"]
    spec_summary = entry["Summary"]

    # 加载 Java 源码
    put_path = os.path.join(JAVA_PROGRAMS_DIR, f"{class_name}.java")
    correct_path = os.path.join(CORRECT_JAVA_DIR, f"{class_name}.java")

    if not os.path.exists(put_path) or not os.path.exists(correct_path):
        return None

    with open(put_path, "r", encoding="utf-8") as f:
        put_code = f.read()

    with open(correct_path, "r", encoding="utf-8") as f:
        correct_code = f.read()

    # 加载测试用例（JSONL：每行一个 `[[args...], expected]`）
    test_file = os.path.join(JSON_TEST_DIR, f"{method_name}.json")
    test_cases = []
    if os.path.exists(test_file):
        with open(test_file, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    tc = json.loads(line)
                    test_cases.append(tc)

    # 提取方法签名
    body = entry["Method_body"]
    sig = body.split("\\n")[0].strip()
    if not sig:
        sig = body.split("\n")[0].strip()

    return {
        "name": method_name,
        "class_name": class_name,
        "spec_summary": spec_summary,
        "put_code": put_code,
        "correct_code": correct_code,
        "test_cases": test_cases,
        "func_signature": sig,
    }
