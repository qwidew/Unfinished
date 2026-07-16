"""诊断与工具命令：环境检查、数据浏览"""
import os
import subprocess

from . import data_loader
from .java_runner import _ensure_compiled, compile_java, run_java_method
from .config import BASE_DIR


def cmd_list():
    """列出所有可用问题"""
    problems = data_loader.list_problems()
    print(f"可用问题: {len(problems)} 个")
    for p in problems:
        prob = data_loader.load_problem(p)
        if prob:
            tc = len(prob["test_cases"])
            print(f"  {p:30s} 类={prob['class_name']:20s} 测试={tc}")


def cmd_check_java():
    """验证 Java 环境：javac + MethodRunner + GCD 反射执行"""
    print("检查 Java 环境...")

    r = subprocess.run(["javac", "-version"], capture_output=True, text=True)
    if r.returncode == 0:
        print(f"  ✅ javac: {r.stderr.strip()}")
    else:
        print(f"  ❌ javac 不可用")
        return False

    ok = _ensure_compiled()
    if ok:
        print(f"  ✅ MethodRunner 编译成功")
    else:
        print(f"  ❌ MethodRunner 编译失败")
        return False

    gcd_path = os.path.join(BASE_DIR, "QuixBugs", "java_programs", "GCD.java")
    with open(gcd_path) as f:
        gcd_code = f.read()
    compile_dir = os.path.join(BASE_DIR, "aid_reproduce", ".temp", "_check_java")
    ok = compile_java(gcd_code, "GCD", compile_dir)
    if not ok:
        print(f"  ❌ GCD.java 编译失败")
        return False

    result = run_java_method("java_programs.GCD", "gcd", [17, 0], extra_cp=compile_dir)
    if result == "17":
        print(f"  ✅ Java 反射执行成功: gcd(17, 0) = {result}")
    else:
        print(f"  ❌ 执行结果异常: {result}")
        return False

    print(f"\n  ✅ Java 环境就绪")
    return True
