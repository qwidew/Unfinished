"""测试 prompt 构建 — 看 D4J 版 prompt 具体长什么样"""
import sys
import os

# 把 framework/ 加到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from aid_reproduce_d4j.data_loader import load_problem
from aid_reproduce_d4j.prompts import build_variant_prompt


def main():
    problem_name = sys.argv[1] if len(sys.argv) > 1 else "lang_14"
    problem = load_problem(problem_name)
    if not problem:
        print(f"❌ 找不到 {problem_name}")
        return

    print(f"=== 问题: {problem_name} ===")
    print(f"  包名:     {problem['package_name']}")
    print(f"  类名:     {problem['class_name']}")
    print(f"  目标类:   {problem['target_class']}")
    print(f"  Summary:  {problem['spec_summary'][:100]}...\n")

    sys_prompt, usr_prompt = build_variant_prompt(
        problem["spec_summary"], problem["put_code"],
        package_name=problem["package_name"],
    )

    print("=" * 60)
    print("  [SYSTEM PROMPT]")
    print("=" * 60)
    print(sys_prompt)

    print("\n" + "=" * 60)
    print("  [USER PROMPT]")
    print("=" * 60)
    print(usr_prompt)


if __name__ == "__main__":
    main()
