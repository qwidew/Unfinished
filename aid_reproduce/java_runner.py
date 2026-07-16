"""Java 编译 + 反射执行封装

通过 MethodRunner.java（编译一次可复用）反射调用任意 QuixBugs Java 方法。
"""
import json
import os
import shutil
import subprocess
import time
from pathlib import Path
from typing import Any, Optional

from .config import BASE_DIR, QUIXBUGS_DIR, TEMP_DIR, COMPILE_TIMEOUT


METHOD_RUNNER_CLASS = "MethodRunner"

def _short_error(stderr: str) -> str:
    """简化 Java 错误信息：只提取异常类型 + 关键原因。"""
    lines = stderr.splitlines()
    # "Exception in thread "main" java.lang.XXX" → 提取 XXX
    for l in lines:
        if "Exception in thread" in l:
            parts = l.split("Exception in thread")[-1].strip()
            # 去掉引号部分：'"main" java.lang.XXX' → 'java.lang.XXX'
            if '"' in parts:
                parts = parts.split('"')[-1].strip()
            return parts
    # Caused by: java.lang.StackOverflowError
    for l in lines:
        if "Caused by:" in l:
            return l.strip()
    # 编译错误：GCD.java:3: 错误: ...
    for l in lines:
        if "错误:" in l or "error:" in l:
            return l.strip()
    # 兜底
    return (lines[0] if lines else "unknown error")[:120]

# MethodRunner.java 路径（本文件所在目录下的 runner/）
_RUNNER_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "runner")
METHOD_RUNNER_SRC = os.path.join(_RUNNER_DIR, f"{METHOD_RUNNER_CLASS}.java")
METHOD_RUNNER_CLASS_FILE = os.path.join(_RUNNER_DIR, f"{METHOD_RUNNER_CLASS}.class")


def _ensure_compiled() -> bool:
    """确保 MethodRunner 已编译。返回是否编译成功。"""
    if os.path.exists(METHOD_RUNNER_CLASS_FILE):
        # 检查源文件是否更新
        src_time = os.path.getmtime(METHOD_RUNNER_SRC)
        cls_time = os.path.getmtime(METHOD_RUNNER_CLASS_FILE)
        if cls_time >= src_time:
            return True

    result = subprocess.run(
        ["javac", "-cp", QUIXBUGS_DIR, "-d", _RUNNER_DIR, METHOD_RUNNER_SRC],
        capture_output=True,
        text=True,
        timeout=COMPILE_TIMEOUT,
    )
    if result.returncode != 0:
        print(f"[JavaRunner] 编译 MethodRunner 失败:\n{result.stderr}")
        return False
    return True


def compile_java(source_code: str, class_name: str, output_dir: str) -> bool:
    """编译单个 Java 类。

    Args:
        source_code: Java 源码文本
        class_name: 类名（如 "GCD"）
        output_dir: 编译输出目录

    Returns:
        编译是否成功
    """
    os.makedirs(output_dir, exist_ok=True)
    java_file = os.path.join(output_dir, f"{class_name}.java")

    # 写入固定包名
    if "package" not in source_code:
        source_code = f"package java_programs;\n\n{source_code}"
    with open(java_file, "w", encoding="utf-8") as f:
        f.write(source_code)

    classpath = os.pathsep.join([QUIXBUGS_DIR, output_dir])
    result = subprocess.run(
        ["javac", "-cp", classpath, "-d", output_dir, java_file],
        capture_output=True,
        text=True,
        timeout=COMPILE_TIMEOUT,
    )
    if result.returncode != 0:
        print(f"[JavaRunner] 编译 {class_name} 失败: {_short_error(result.stderr)}")
        return False
    return True


def run_java_method(full_class_name: str, method_name: str,
                    args: list[Any], extra_cp: Optional[str] = None) -> Optional[str]:
    """通过 MethodRunner 反射执行 Java 方法。

    Args:
        full_class_name: 完整类名，如 "java_programs.GCD"
        method_name: 方法名
        args: Python 列表形式的参数（将被 JSON 序列化后传给 Java）
        extra_cp: 额外的 classpath（编译变体输出目录）

    Returns:
        方法返回值的 JSON 字符串。执行失败返回 None。
    """
    if not _ensure_compiled():
        return None

    args_json = json.dumps(args)
    classpath = _RUNNER_DIR
    if extra_cp:
        classpath = os.pathsep.join([classpath, extra_cp])
    classpath = os.pathsep.join([classpath, QUIXBUGS_DIR])

    try:
        result = subprocess.run(
            ["java", "-cp", classpath, METHOD_RUNNER_CLASS,
             full_class_name, method_name, args_json],
            capture_output=True,
            text=True,
            timeout=COMPILE_TIMEOUT,
        )
        if result.returncode != 0:
            print(f"[JavaRunner] 执行 {full_class_name}.{method_name} 失败: {_short_error(result.stderr)}")
            return None
        stdout = result.stdout.strip()
        return stdout if stdout else None

    except subprocess.TimeoutExpired:
        print(f"[JavaRunner] 执行超时: {full_class_name}.{method_name}")
        return None
    except Exception as e:
        print(f"[JavaRunner] 执行异常: {e}")
        return None


def run_test(put_code: str, class_name: str, method_name: str,
             test_input: list, compile_dir: Optional[str] = None) -> Optional[str]:
    """编译 Java 源码并对指定输入执行测试。

    Args:
        put_code: Java 源码
        class_name: 类名
        method_name: 方法名
        test_input: 测试输入参数列表
        compile_dir: 编译输出目录。为 None 则使用临时目录。

    Returns:
        执行输出的 JSON 字符串，失败返回 None。
    """
    if compile_dir is None:
        compile_dir = os.path.join(TEMP_DIR, f"compile_{class_name}_{int(time.time())}")

    ok = compile_java(put_code, class_name, compile_dir)
    if not ok:
        return None

    return run_java_method(
        f"java_programs.{class_name}",
        method_name,
        test_input,
        extra_cp=compile_dir,
    )
