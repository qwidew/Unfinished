#!/usr/bin/env python3
"""AID 复现 — CLI 入口

用法:
  python -m aid_reproduce.main --problem gcd --k 4 --inputs 20
  python -m aid_reproduce.main --all                  # 跑所有问题
  python -m aid_reproduce.main --list                  # 列出可用问题
  python -m aid_reproduce.main --check-java            # 验证 Java 环境
"""
import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from . import data_loader, pipeline
from .diagnostics import cmd_list, cmd_check_java


def cmd_run_single(problem, k, inputs, output):
    """运行单个问题"""
    print(f"\n运行问题: {problem} (k={k}, inputs={inputs})")
    result = pipeline.run_aid(problem, k=k, n_inputs=inputs)

    if output and result:
        out_path = output
        os.makedirs(os.path.dirname(out_path) if os.path.dirname(out_path) else ".", exist_ok=True)
        with open(out_path, "w", encoding="utf-8") as f:
            summary = {k: v for k, v in result.items()
                      if k not in ("passed_variants", "all_variants",
                                  "test_inputs", "test_cases",
                                  "diffs", "put_outputs", "variant_outputs")}
            json.dump(summary, f, indent=2, ensure_ascii=False, default=str)
        print(f"结果已保存到: {out_path}")

    return result


def cmd_run_all(k, inputs, output=None):
    """运行所有问题（使用 run_aid_batch 聚合 5 指标）"""
    problems = data_loader.list_problems()
    print(f"\n将运行 {len(problems)} 个问题: {', '.join(problems)}")
    batch = pipeline.run_aid_batch(problems, k=k, n_inputs=inputs)

    print(f"\n{'#'*70}")
    print(f"# 各问题详情")
    print(f"{'#'*70}")
    for prob in sorted(batch["results"]):
        r = batch["results"][prob]
        if r and r.get("five_metrics"):
            f5 = r["five_metrics"]
            print(f"  {prob:25s} CSR={f5['compile_success_rate']:.2%} "
                  f"PR={f5['pass_rate']:.2%} BDR={f5['bug_detection_rate']:.0%} "
                  f"LC={f5['line_coverage']:.2%} BC={f5['branch_coverage']:.2%}")
        else:
            status = r["status"] if r else "failed"
            print(f"  {prob:25s} [{status}]")

    if output:
        # 精简输出：只存变体、测试用例、最终结果
        out_data = {
            "aggregate": batch.get("aggregate"),
            "problems": {},
        }
        for prob in sorted(batch["results"]):
            r = batch["results"][prob]
            if r is None:
                out_data["problems"][prob] = {"status": "failed"}
                continue
            out_data["problems"][prob] = {
                "status": r.get("status"),
                "five_metrics": r.get("five_metrics"),
                "metrics": r.get("metrics"),
                "n_passed_variants": r.get("n_passed_variants", 0),
                "n_all_variants": r.get("n_all_variants", 0),
                "n_inputs": r.get("n_inputs", 0),
                "n_test_cases": r.get("n_test_cases", 0),
                "passed_variants": r.get("passed_variants", []),
                "test_cases": r.get("test_cases", []),
                "diffs": r.get("diffs", []),
            }
        os.makedirs(os.path.dirname(output) if os.path.dirname(output) else ".", exist_ok=True)
        with open(output, "w", encoding="utf-8") as f:
            json.dump(out_data, f, indent=2, ensure_ascii=False, default=str)
        print(f"\n结果已保存到: {output}")

    return batch


def main():
    parser = argparse.ArgumentParser(description="AID 复现脚本 — QuixBugs (Java)")
    parser.add_argument("--problem", "-p", type=str, default=None, help="问题名（如 gcd）")
    parser.add_argument("--all", "-a", action="store_true", help="运行所有问题")
    parser.add_argument("--list", "-l", action="store_true", help="列出可用问题")
    parser.add_argument("--check-java", action="store_true", help="验证 Java 环境")
    parser.add_argument("--k", type=int, default=4, help="程序变体数量（默认 4）")
    parser.add_argument("--inputs", "-n", type=int, default=20, help="输入生成数量（默认 20）")
    parser.add_argument("--output", "-o", type=str, default=None, help="结果输出路径（JSON）")

    args = parser.parse_args()

    if args.list:
        cmd_list()
    elif args.check_java:
        cmd_check_java()
    elif args.all:
        cmd_run_all(k=args.k, inputs=args.inputs, output=args.output)
    elif args.problem:
        cmd_run_single(args.problem, args.k, args.inputs, args.output)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
