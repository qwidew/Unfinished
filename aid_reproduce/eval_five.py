"""5 指标评估（替代原 Precision/Recall/F1）

指标：
  1. 编译成功率 — 生成的 Java 测试文件能成功编译的比例
  2. 通过率     — 测试在正确版本上不抛异常的比例（使用现有 MethodRunner 执行）
  3. 缺陷检测率 — 至少有一个测试在缺陷版本上失败、在正确版本上通过
  4. 分支覆盖率 — JaCoCo branch coverage
  5. 语句覆盖率 — JaCoCo line coverage
"""
import json
import os
import re
import shutil
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from typing import Any, Optional

from .config import (BASE_DIR, QUIXBUGS_DIR, TEMP_DIR, COMPILE_TIMEOUT,
                     RUN_TIMEOUT, JACOCO_SUITE_TIMEOUT, JACOCO_REPORT_TIMEOUT,
                     DOWNLOAD_TIMEOUT, JAVA_VERSION_TIMEOUT)
from .java_runner import compile_java, _ensure_compiled, _RUNNER_DIR, _short_error

# ── JaCoCo ──────────────────────────────────────────────────────────
JACOCO_VERSION = "0.8.11"
_TOOLS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".tools")
_JACOCO_AGENT_JAR = os.path.join(_TOOLS_DIR, f"jacocoagent-{JACOCO_VERSION}.jar")
_JACOCO_CLI_JAR = os.path.join(_TOOLS_DIR, f"jacococli-{JACOCO_VERSION}.jar")
_JACOCO_ZIP = os.path.join(_TOOLS_DIR, f"jacoco-{JACOCO_VERSION}.zip")
_JACOCO_ZIP_URL = (
    f"https://repo1.maven.org/maven2/org/jacoco/jacoco/{JACOCO_VERSION}/"
    f"jacoco-{JACOCO_VERSION}.zip"
)


def _download_jacoco() -> tuple[Optional[str], Optional[str]]:
    """下载 JaCoCo zip（如缺失），解压出 agent + cli jar。"""
    os.makedirs(_TOOLS_DIR, exist_ok=True)
    if os.path.exists(_JACOCO_AGENT_JAR) and os.path.exists(_JACOCO_CLI_JAR):
        return _JACOCO_AGENT_JAR, _JACOCO_CLI_JAR

    import zipfile
    try:
        from urllib.request import urlopen
    except ImportError:
        try:
            from urllib2 import urlopen
        except ImportError:
            print("  ⚠️  JaCoCo 下载需要 Python urllib")
            return None, None

    if not os.path.exists(_JACOCO_ZIP):
        print(f"  ⬇️  下载 jacoco-{JACOCO_VERSION}.zip ...")
        try:
            with urlopen(_JACOCO_ZIP_URL, timeout=DOWNLOAD_TIMEOUT) as resp:
                data = resp.read()
            with open(_JACOCO_ZIP, "wb") as f:
                f.write(data)
        except Exception as e:
            print(f"  ⚠️  下载失败: {e}")
            return None, None

    try:
        with zipfile.ZipFile(_JACOCO_ZIP) as zf:
            for name in zf.namelist():
                if name.endswith("jacocoagent.jar"):
                    with open(_JACOCO_AGENT_JAR, "wb") as f:
                        f.write(zf.read(name))
                elif name.endswith("jacococli.jar"):
                    with open(_JACOCO_CLI_JAR, "wb") as f:
                        f.write(zf.read(name))
    except Exception as e:
        print(f"  ⚠️  解压失败: {e}")
        return None, None

    if os.path.exists(_JACOCO_AGENT_JAR) and os.path.exists(_JACOCO_CLI_JAR):
        return _JACOCO_AGENT_JAR, _JACOCO_CLI_JAR
    print(f"  ⚠️  解压后未找到 jar 文件")
    return None, None


# ── 签名解析 ────────────────────────────────────────────────────────

def _parse_java_signature(func_sig: str) -> tuple:
    """>>> _parse_java_signature("public static int gcd(int a, int b)")
    ('int', 'gcd', ['int', 'int'])"""
    sig = func_sig.strip()
    # 去掉方法体末尾的 {（Desc.json 的签名包含 {）
    if "{" in sig:
        sig = sig[:sig.index("{")].strip()
    paren = sig.index("(") if "(" in sig else len(sig)
    before = sig[:paren].strip()
    parts = before.split()
    if not parts:
        return "void", "unknown", []
    method_name = parts[-1]
    return_type = parts[-2] if len(parts) >= 2 else "void"

    inside = sig[paren:] if paren < len(sig) else ""
    inside = inside.strip("()")
    if not inside.strip():
        return return_type, method_name, []

    raw = inside.split(",")
    types = []
    for rp in raw:
        rp = rp.strip()
        if not rp:
            continue
        no_gen = re.sub(r"<[^>]*>", "", rp).strip()
        tokens = no_gen.split()
        if len(tokens) <= 1:
            types.append(tokens[0] if tokens else "")
        else:
            # 去掉最后一个 token（变量名），前面的合并为类型
            # "int [][] items" → ["int", "[][]", "items"] → "int[][]"
            pt = "".join(tokens[:-1]).replace(" ", "")
            types.append(pt)
    return return_type, method_name, types


# ── Java 参数格式化 ────────────────────────────────────────────────

def _fmt_arg(arg: Any, param_type: str) -> str:
    """将 Python 值格式化为 Java 源码表达式。
    支持：int, double, boolean, String, int[], int[][], ArrayList<Integer>"""
    if arg is None:
        return "null"
    pt = param_type.replace(" ", "")
    if pt in ("int", "Integer", "long", "Long"):
        return str(int(arg))
    if pt in ("double", "Double", "float", "Float"):
        return repr(float(arg))
    if pt in ("boolean", "Boolean"):
        return "true" if arg else "false"
    if pt == "String":
        return json.dumps(str(arg))
    if pt in ("int[]", "Integer[]"):
        if isinstance(arg, list):
            return "new int[]{" + ", ".join(str(int(x)) for x in arg) + "}"
    if pt in ("int[][]", "Integer[][]"):
        if isinstance(arg, list):
            rows = ", ".join("{" + ", ".join(str(int(x)) for x in row) + "}" for row in arg)
            return "new int[][]{" + rows + "}"
    # ArrayList / List / raw list → 用 Arrays.asList
    if pt.startswith("ArrayList") or pt.startswith("List") or pt.startswith("Set"):
        return _fmt_list_arg(arg)
    # Map / HashMap
    if pt.startswith("Map") or pt.startswith("HashMap"):
        return _fmt_map_arg(arg)
    # 兜底
    if isinstance(arg, bool):
        return "true" if arg else "false"
    if isinstance(arg, (int, float)):
        return str(arg)
    if isinstance(arg, str):
        return json.dumps(arg)
    if isinstance(arg, (list, tuple)):
        return _fmt_list_arg(arg)
    return str(arg)


def _fmt_list_arg(arg: list) -> str:
    """格式化 ArrayList。"""
    if not arg:
        return "new java.util.ArrayList()"
    items = []
    for x in arg:
        if isinstance(x, bool):
            items.append("true" if x else "false")
        elif isinstance(x, (int, float)):
            items.append(str(x))
        elif isinstance(x, str):
            items.append(json.dumps(x))
        elif isinstance(x, (list, tuple)):
            # 嵌套 list — 需要确定是整数还是字符串
            if all(isinstance(e, int) for e in x):
                items.append("java.util.Arrays.asList(" + ", ".join(str(e) for e in x) + ")")
            else:
                items.append("java.util.Arrays.asList(" + ", ".join(json.dumps(str(e)) for e in x) + ")")
        else:
            items.append(json.dumps(str(x)))
    return "new java.util.ArrayList<>(java.util.Arrays.asList(" + ", ".join(items) + "))"


def _fmt_map_arg(arg: dict) -> str:
    """简化 Map 格式化（只处理 String→简单值）。"""
    if not arg:
        return "new java.util.HashMap()"
    entries = []
    for k, v in arg.items():
        ks = json.dumps(str(k)) if isinstance(k, str) else str(k)
        vs = json.dumps(str(v)) if isinstance(v, str) else str(v)
        entries.append(f"put({ks}, {vs})")
    return "new java.util.HashMap(){{" + "; ".join(entries) + ";}}"


# ── 判断是否为"可编译"的类型 ──────────────────────────────────────

_COMPILABLE_TYPES = {
    "int", "long", "double", "float", "boolean", "String",
    "Integer", "Long", "Double", "Float", "Boolean", "Character",
}


def _is_compilable_params(param_types: list[str]) -> bool:
    """判断所有参数类型是否都能生成编译的 Java 源码。"""
    for pt in param_types:
        if pt in _COMPILABLE_TYPES:
            continue
        if re.match(r"(int|Integer)(\[\])+", pt):
            continue
        if pt.startswith("ArrayList") or pt.startswith("List"):
            # 只有 ArrayList<Integer>/List<String> 这类简单泛型可以直接生成
            continue
        return False
    return True


# ── 生成 Java 测试文件 ─────────────────────────────────────────────

def _gen_direct_test(class_name: str, method_name: str,
                     return_type: str, args: list,
                     param_types: list[str], oracle: str,
                     idx: int) -> Optional[str]:
    """生成使用直接方法调用的测试文件源码。参数类型不可编译时返回 None。"""
    if not _is_compilable_params(param_types):
        return None

    formatted = [_fmt_arg(a, t) for a, t in zip(args, param_types)]
    args_joined = ", ".join(formatted)
    rt = return_type.split("<")[0] if return_type else "Object"

    if rt in ("void",):
        call = f"            obj.{method_name}({args_joined});"
        check = f"""            System.out.println("PASS");"""
    else:
        call = f"            {rt} result = obj.{method_name}({args_joined});"
        # 根据返回类型构造断言表达式
        if rt in ("boolean", "Boolean"):
            check = f"""            if (result == {oracle}) {{
                System.out.println("PASS");
            }} else {{
                System.out.println("FAIL:" + result);
            }}"""
        elif rt in ("int", "long", "Integer", "Long"):
            check = f"""            if (result == {oracle}) {{
                System.out.println("PASS");
            }} else {{
                System.out.println("FAIL:" + result);
            }}"""
        elif rt in ("double", "Double"):
            check = f"""            double _expected = {oracle};
            if (Math.abs(result - _expected) < 1e-9) {{
                System.out.println("PASS");
            }} else {{
                System.out.println("FAIL:" + result);
            }}"""
        elif rt in ("float",):
            check = f"""            float _expected = {oracle}f;
            if (Math.abs(result - _expected) < 1e-6f) {{
                System.out.println("PASS");
            }} else {{
                System.out.println("FAIL:" + result);
            }}"""
        elif rt == "String":
            check = f"""            if (result.equals({json.dumps(oracle)}) || result.equals({json.dumps(str(oracle))})) {{
                System.out.println("PASS");
            }} else {{
                System.out.println("FAIL:" + result);
            }}"""
        else:
            # 兜底
            check = f"""            if (result == {oracle}) {{
                System.out.println("PASS");
            }} else {{
                System.out.println("FAIL:" + result);
            }}"""

    return f"""import java_programs.*;
import java.util.*;
public class {class_name}_Test_{idx:04d} {{
    public static void main(String[] a) {{
        try {{
            {class_name} obj = new {class_name}();
{call}
{check}
        }} catch (Throwable e) {{
            System.out.println("FAIL:" + e.getClass().getName());
        }}
    }}
}}
"""


# ── 编译 & 运行测试文件 ───────────────────────────────────────────

def _compile_one(java_path: str, cls_name: str, out_dir: str, cp: str) -> bool:
    os.makedirs(out_dir, exist_ok=True)
    dst = os.path.join(out_dir, f"{cls_name}.java")
    shutil.copy2(java_path, dst)
    r = subprocess.run(
        ["javac", "-implicit:none", "-cp", cp, "-d", out_dir, dst],
        capture_output=True, text=True, timeout=COMPILE_TIMEOUT,
    )
    if r.returncode != 0:
        # 只打印关键行
        err_lines = r.stderr.splitlines()
        brief = [l for l in err_lines if "错误:" in l or "error:" in l or "^" in l]
        if brief:
            print(f"    javac: {'; '.join(brief[:3])}")
        else:
            print(f"    javac: {err_lines[0][:120] if err_lines else '?'}")
    return r.returncode == 0


def _run_one(cls_name: str, cp: str, timeout=RUN_TIMEOUT) -> dict:
    try:
        r = subprocess.run(
            ["java", "-cp", cp, cls_name],
            capture_output=True, text=True, timeout=timeout,
        )
        if r.returncode != 0:
            return {"status": "error", "stdout": r.stdout.strip(), "stderr": r.stderr.strip()}
        return {"status": "ok", "stdout": r.stdout.strip(), "stderr": ""}
    except subprocess.TimeoutExpired:
        return {"status": "timeout", "stdout": "", "stderr": "Timeout"}
    except Exception as e:
        return {"status": "error", "stdout": "", "stderr": str(e)}


# ── 覆盖率解析 ─────────────────────────────────────────────────────

def _parse_jacoco_xml(xml_path: str) -> dict:
    if not os.path.exists(xml_path):
        return {"line_rate": 0.0, "branch_rate": 0.0}
    tree = ET.parse(xml_path)
    lm, lc, bm, bc = 0, 0, 0, 0
    for sf in tree.findall(".//sourcefile"):
        for c in sf.findall("counter"):
            t, m, v = c.attrib["type"], int(c.attrib["missed"]), int(c.attrib["covered"])
            if t == "LINE":
                lm += m; lc += v
            elif t == "BRANCH":
                bm += m; bc += v
    lt = lm + lc
    bt = bm + bc
    return {
        "line_rate": round(lc / lt, 4) if lt > 0 else 0.0,
        "branch_rate": round(bc / bt, 4) if bt > 0 else 0.0,
    }


# ── 重写包名 ───────────────────────────────────────────────────────

def _rewrite_to_java_programs(source: str) -> str:
    """将源码中的包声明改写为 java_programs。"""
    s = re.sub(r'package\s+[\w.]+;', 'package java_programs;', source)
    if "package java_programs;" not in s:
        s = "package java_programs;\n\n" + s
    return s


# ══════════════════════════════════════════════════════════════════════
#  主入口
# ══════════════════════════════════════════════════════════════════════

def evaluate_five_metrics(
    test_cases: list[tuple[list, str]],
    put_code: str,
    correct_code: str,
    class_name: str,
    method_name: str,
    func_signature: str,
) -> dict:
    """5 指标评估主入口。

    Args:
        test_cases: [(input, oracle), ...]
        put_code: PUT Java 源码
        correct_code: 正确版本 Java 源码
        class_name: 类名
        method_name: 方法名
        func_signature: 如 "public static int gcd(int a, int b)"

    Returns:
        {compile_success_rate, pass_rate, bug_detection_rate,
         branch_coverage, line_coverage, detail: {...}}
    """
    print(f"\n{'='*60}")
    print(f"  [五维评估] {class_name}.{method_name}  |  测试用例数={len(test_cases)}")
    print(f"{'='*60}")

    blank = {"compile_success_rate": 0.0, "pass_rate": 0.0,
             "bug_detection_rate": 0.0, "branch_coverage": 0.0, "line_coverage": 0.0,
             "detail": {}}

    if not test_cases:
        blank["detail"] = {"total_tests": 0, "error": "empty"}
        return blank

    return_type, _, param_types = _parse_java_signature(func_signature)
    print(f"  签名: {return_type} {method_name}({', '.join(param_types)})")

    ts = int(time.time())
    eval_dir = os.path.join(TEMP_DIR, f"eval5_{class_name}_{ts}")
    src_dir = os.path.join(eval_dir, "src")
    bin_dir = os.path.join(eval_dir, "bin")
    correct_bin = os.path.join(eval_dir, "correct")
    put_bin = os.path.join(eval_dir, "put")
    os.makedirs(src_dir, exist_ok=True)
    os.makedirs(bin_dir, exist_ok=True)

    all_compile_ok = True
    is_compilable = _is_compilable_params(param_types)
    print(f"  参数可编译: {'✅' if is_compilable else '❌ 部分类型需反射调用'}")

    # ── 0. 编译正确版 & PUT ──
    print(f"  [0/4] 编译正确版本 & PUT ...")
    _ensure_compiled()
    ok_c = compile_java(_rewrite_to_java_programs(correct_code), class_name, correct_bin)
    ok_p = compile_java(_rewrite_to_java_programs(put_code), class_name, put_bin)
    if not ok_c or not ok_p:
        print(f"  ❌ 编译失败: correct={'✅' if ok_c else '❌'}, put={'✅' if ok_p else '❌'}")
        blank["detail"] = {"total_tests": len(test_cases), "error": "compile correct/put failed"}
        return blank

    n = len(test_cases)

    # ── A. 编译成功率 ──
    print(f"  [1/4] 生成并编译测试文件 ...")
    compile_ok_count = 0
    compile_total = 0
    compile_errors = []
    compiled_infos = []  # 记录编译通过的测试信息
    for idx, (inp, oracle) in enumerate(test_cases):
        if not _is_compilable_params(param_types):
            continue
        compile_total += 1
        src = _gen_direct_test(class_name, method_name, return_type, inp, param_types, oracle, idx)
        if src is None:
            continue
        fname = f"{class_name}_Test_{idx:04d}.java"
        fpath = os.path.join(src_dir, fname)
        with open(fpath, "w", encoding="utf-8") as f:
            f.write(src)
        # 只用 QuixBugs 做编译依赖（pre-compiled .class 足够）
        cp = os.pathsep.join([bin_dir, QUIXBUGS_DIR])
        ok = _compile_one(fpath, f"{class_name}_Test_{idx:04d}", bin_dir, cp)
        if ok:
            compile_ok_count += 1
            compiled_infos.append({
                "idx": idx,
                "test_class": f"{class_name}_Test_{idx:04d}",
                "inp": inp,
            })
        else:
            all_compile_ok = False
            compile_errors.append(f"#{idx:04d}")
    compile_success_rate = round(compile_ok_count / compile_total, 4) if compile_total > 0 else 0.0
    print(f"  📊 {compile_ok_count}/{compile_total} 编译通过 ({compile_success_rate:.2%})"
          + (f", 失败: {', '.join(compile_errors[:5])}" if compile_errors else ""))

    # ── B. 通过率（运行编译后的测试 → 正确版本）──
    print(f"  [2/4] 运行编译测试 → 正确版本 ...")
    pass_count = 0
    for ci in compiled_infos:
        cp = os.pathsep.join([bin_dir, correct_bin, _RUNNER_DIR, QUIXBUGS_DIR])
        r = _run_one(ci["test_class"], cp)
        ci["pass"] = (r["status"] == "ok" and r["stdout"].startswith("PASS"))
        ci["_run_result"] = r  # 存起来给下一步用
        if ci["pass"]:
            tag = "✅"
            msg = ""
            pass_count += 1
        elif r["status"] == "timeout":
            tag = "⏰"
            msg = "超时"
        elif r["status"] == "error":
            tag = "💥"
            msg = _short_error(r["stderr"])[:80]
        else:
            # stdout 有内容但不是 PASS → 输出不匹配
            actual = r["stdout"].replace("FAIL:", "").strip()
            tag = "❌"
            msg = f"期望通过, 实际={actual[:80]}"
        inp_str = str(ci["inp"])
        print(f"    {tag}  #{ci['idx']:04d} 输入={inp_str[:60]}  {msg}")
    pass_rate = round(pass_count / compile_ok_count, 4) if compile_ok_count > 0 else 0.0
    print(f"  📊 {pass_count}/{compile_ok_count} 通过 ({pass_rate:.2%})")

    # ── C. 缺陷检测率（运行编译测试 → 缺陷版本）──
    print(f"  [3/4] 运行编译测试 → 缺陷版本 ...")
    bug_inputs = 0
    for ci in compiled_infos:
        # 在缺陷版本上运行
        cp_put = os.pathsep.join([bin_dir, put_bin, _RUNNER_DIR, QUIXBUGS_DIR])
        r_put = _run_one(ci["test_class"], cp_put)
        fails_on_put = not (r_put["status"] == "ok" and r_put["stdout"].startswith("PASS"))
        # 缺陷 = 正确版通过 + 缺陷版失败
        if ci["pass"] and fails_on_put:
            bug_inputs += 1
            ci["detects_bug"] = True
        else:
            ci["detects_bug"] = False
        # 每条输出
        if ci.get("detects_bug"):
            print(f"    🐛  #{ci['idx']:04d} 输入={str(ci['inp'])[:60]}  缺陷版失败 → 检出")
        elif not ci["pass"]:
            pass  # 正确版已经失败了，没必要再报一遍
        elif r_put["status"] == "timeout":
            print(f"    ⏰  #{ci['idx']:04d} 输入={str(ci['inp'])[:60]}  缺陷版超时（也算触发）")
        elif r_put["status"] == "error":
            err_msg = _short_error(r_put["stderr"])[:60]
            print(f"    💥  #{ci['idx']:04d} 输入={str(ci['inp'])[:60]}  缺陷版崩溃: {err_msg}")
        else:
            actual = r_put["stdout"].replace("FAIL:", "").strip()
            print(f"    ❌  #{ci['idx']:04d} 输入={str(ci['inp'])[:60]}  缺陷版也通过了, 实际={actual[:40]}")
    bug_detection_rate = 1.0 if bug_inputs > 0 else 0.0
    bug_trigger_rate = round(bug_inputs / compile_ok_count, 4) if compile_ok_count > 0 else 0.0
    print(f"  📊 测试缺陷触发率: {bug_inputs}/{compile_ok_count} ({bug_trigger_rate:.2%})  "
          f"|  缺陷检测率={'✅' if bug_inputs > 0 else '❌'}")

    # ── D. 覆盖率（JaCoCo + 编译测试）──
    print(f"  [4/4] JaCoCo 覆盖率采集 ...")
    line_cov, branch_cov = 0.0, 0.0
    agent_jar, cli_jar = _download_jacoco()
    if agent_jar and cli_jar:
        line_cov, branch_cov = _run_jacoco(
            compiled_infos, class_name, correct_bin, bin_dir, eval_dir,
            agent_jar, cli_jar,
        )
    else:
        print("  ⚠️  JaCoCo 不可用，跳过覆盖率")
    print(f"  📊 语句覆盖率: {line_cov:.2%}, 分支覆盖率: {branch_cov:.2%}")

    result = {
        "compile_success_rate": compile_success_rate,
        "pass_rate": pass_rate,
        "bug_trigger_rate": bug_trigger_rate,       # 多少比例的测试触发了缺陷
        "bug_detection_rate": bug_detection_rate,   # 是否有至少一个测试检出缺陷
        "line_coverage": line_cov,
        "branch_coverage": branch_cov,
        "detail": {
            "total_tests": n,
            "compile_total": compile_total,
            "compile_passed": compile_ok_count,
            "pass_on_correct": pass_count,
            "bug_detecting_inputs": bug_inputs,
            "known_bugs": 1,  # 每个 QuixBugs 程序已知 1 个缺陷
            "detected_bugs": 1 if bug_inputs > 0 else 0,
        },
    }

    _print_summary(result)
    return result


# ── JaCoCo 执行 ───────────────────────────────────────────────────

def _run_jacoco(
    compiled_infos: list[dict],
    class_name: str,
    correct_bin: str, bin_dir: str, eval_dir: str,
    agent_jar: str, cli_jar: str,
) -> tuple[float, float]:
    """运行编译测试 + JaCoCo agent → 解析覆盖率。"""
    exec_file = os.path.join(eval_dir, "coverage.exec")
    xml_file = os.path.join(eval_dir, "coverage.xml")

    java_bin = "java"
    for p in ["java",
              os.path.join(os.environ.get("JAVA_HOME", ""), "bin", "java")]:
        try:
            subprocess.run([p, "-version"], capture_output=True, timeout=JAVA_VERSION_TIMEOUT)
            java_bin = p
            break
        except OSError:
            continue

    if not compiled_infos:
        return 0.0, 0.0

    # 用 batch suite 一次运行所有编译测试，避免逐个启动 JVM
    suite_class = f"_EvalSuite_{class_name}"
    entries = [ci["test_class"] for ci in compiled_infos]
    body = "\n".join(
        f'        try {{ Class.forName("{cls}").getMethod("main", String[].class).invoke(null, (Object)new String[0]); }} catch (Throwable e) {{}}'
        for cls in entries
    )
    suite_src = f"""public class {suite_class} {{
    public static void main(String[] args) throws Exception {{
{body}
    }}
}}
"""
    suite_java = os.path.join(eval_dir, f"{suite_class}.java")
    with open(suite_java, "w", encoding="utf-8") as f:
        f.write(suite_src)

    # 编译 suite
    suite_bin = os.path.join(eval_dir, "suite_bin")
    os.makedirs(suite_bin, exist_ok=True)
    suite_cp = os.pathsep.join([bin_dir, correct_bin, _RUNNER_DIR, QUIXBUGS_DIR])
    result = subprocess.run(
        ["javac", "-cp", suite_cp, "-d", suite_bin, suite_java],
        capture_output=True, text=True, timeout=COMPILE_TIMEOUT,
    )
    if result.returncode != 0:
        print(f"  ⚠️  Suite 编译失败，回退到逐个运行")
        # 逐个运行
        first = True
        for ci in compiled_infos:
            cp = os.pathsep.join([bin_dir, correct_bin, _RUNNER_DIR, QUIXBUGS_DIR])
            cmd = [java_bin,
                   f"-javaagent:{agent_jar}=destfile={exec_file}{',append=true' if not first else ''}",
                   "-cp", cp, ci["test_class"]]
            try:
                subprocess.run(cmd, capture_output=True, text=True, timeout=RUN_TIMEOUT)
            except Exception:
                pass
            first = False
    else:
        # 运行 suite
        run_cp = os.pathsep.join([suite_bin, bin_dir, correct_bin, _RUNNER_DIR, QUIXBUGS_DIR])
        try:
            subprocess.run(
                [java_bin, f"-javaagent:{agent_jar}=destfile={exec_file}",
                 "-cp", run_cp, suite_class],
                capture_output=True, text=True, timeout=JACOCO_SUITE_TIMEOUT,
            )
        except Exception:
            print("  ⚠️  Suite 执行失败（超时或异常），回退到逐个运行")
            first = True
            for ci in compiled_infos:
                cp = os.pathsep.join([bin_dir, correct_bin, _RUNNER_DIR, QUIXBUGS_DIR])
                cmd = [java_bin,
                       f"-javaagent:{agent_jar}=destfile={exec_file}{',append=true' if not first else ''}",
                       "-cp", cp, ci["test_class"]]
                try:
                    subprocess.run(cmd, capture_output=True, text=True, timeout=RUN_TIMEOUT)
                except Exception:
                    pass
                first = False

    if not os.path.exists(exec_file):
        print("  ⚠️  未生成 coverage.exec")
        return 0.0, 0.0

    try:
        subprocess.run(
            [java_bin, "-jar", cli_jar, "report", exec_file,
             "--classfiles", correct_bin,
             "--xml", xml_file],
            capture_output=True, text=True, timeout=JACOCO_REPORT_TIMEOUT,
        )
    except Exception:
        print("  ⚠️  JaCoCo report 生成失败")
        return 0.0, 0.0

    cov = _parse_jacoco_xml(xml_file)
    return cov["line_rate"], cov["branch_rate"]


# ── 输出 ───────────────────────────────────────────────────────────

def _print_summary(r: dict):
    print(f"\n{'#'*60}")
    print(f"# 五维评估结果")
    print(f"{'#'*60}")
    print(f"  编译成功率:     {r['compile_success_rate']:.2%}")
    print(f"  通过率:         {r['pass_rate']:.2%}")
    print(f"  缺陷检测率:     {r['bug_detection_rate']:.0%}")
    print(f"  语句覆盖率:     {r['line_coverage']:.2%}")
    print(f"  分支覆盖率:     {r['branch_coverage']:.2%}")
    d = r.get("detail", {})
    if d and d.get("total_tests", 0) > 0:
        print(f"  详情: 编译 {d.get('compile_passed',0)}/{d.get('compile_total',0)} 通过, "
              f"正确版通过 {d.get('pass_on_correct',0)}/{d.get('compile_passed',0)}, "
              f"缺陷触发 {d.get('bug_detecting_inputs',0)} 个测试")
    print(f"{'#'*60}\n")
