"""加载 Defects4J 数据"""
import json
import os
import re
from typing import Optional

from .config import D4J_DESC_JSON


def list_problems():
    with open(D4J_DESC_JSON, "r", encoding="utf-8") as f:
        data = json.load(f)
    seen = set()
    problems = []
    for item in data:
        um = item["Under_test_method"]
        pn = um["project_num"]
        if pn not in seen:
            seen.add(pn)
            problems.append(pn)
    return sorted(problems)


def _extract_package(target_class: str) -> str:
    parts = target_class.split(".")
    if len(parts) > 1:
        return ".".join(parts[:-1])
    return ""


def _build_full_class(imports, class_decl, fields, constructors, all_sigs,
                      buggy_method, correct_method, package_name, class_name):
    import_lines = "\n".join(imports) if imports else ""
    field_lines = "\n    ".join(fields) if fields else ""
    if field_lines:
        field_lines = "\n    " + field_lines + "\n"

    constr_clean = constructors or ""
    constr_clean = re.sub(r"^```java\n?", "", constr_clean, flags=re.MULTILINE)
    constr_clean = re.sub(r"\n?```\s*$", "", constr_clean, flags=re.MULTILINE)
    if constr_clean.strip():
        constr_clean = "\n" + constr_clean + "\n"

    other_methods = _gen_method_stubs(all_sigs or "", class_name, buggy_method, correct_method)

    def make_source(method_body):
        src = f"package {package_name};\n\n"
        if import_lines:
            src += import_lines + "\n\n"
        src += class_decl + " {\n"
        if field_lines:
            src += field_lines
        if constr_clean.strip():
            src += constr_clean
        if other_methods.strip():
            src += other_methods + "\n"
        src += method_body + "\n}\n"
        return src

    buggy_src = make_source(buggy_method)
    correct_src = make_source(correct_method) if correct_method else buggy_src
    return buggy_src, correct_src


def _gen_method_stubs(all_sigs, class_name, buggy_method, correct_method):
    _KEYWORDS = {"abstract","assert","boolean","break","byte","case","catch","char",
        "class","const","continue","default","do","double","else","enum","extends",
        "false","final","finally","float","for","goto","if","implements","import",
        "instanceof","int","interface","long","native","new","null","package","private",
        "protected","public","return","short","static","strictfp","super","switch",
        "synchronized","this","throw","throws","transient","true","try","void","volatile","while"}
    buggy_name = _extract_method_name(buggy_method)
    correct_name = _extract_method_name(correct_method) if correct_method else ""
    skip_names = {buggy_name, correct_name, class_name}
    stubs = []
    for raw_line in all_sigs.split("\\n"):
        line = raw_line.strip()
        if not line:
            continue
        m = re.match(
            r'^(?:(?:public|private|protected|static|final|abstract|synchronized|native)\s+)*'
            r'(\S+(?:\[\])?(?:<[^>]*>)?)\s+(\w+)\s*\(([^)]*)\)\s*(?:throws\s+\S+(?:,\s*\S+)*)?\s*;?$',
            line,
        )
        if not m:
            continue
        ret_type = m.group(1)
        mname = m.group(2)
        params_str = m.group(3).strip()
        if mname in _KEYWORDS or ret_type in _KEYWORDS:
            continue
        if mname in skip_names:
            continue
        if ret_type in ("T", "E", "K", "V", "?"):
            continue
        param_types_raw = [p.split()[-1] if p.strip() else "" for p in params_str.split(",") if p.strip()]
        if any(p in ("Node","Context","JSType","Scope","Function","Compiler","T","E","K","V") for p in param_types_raw):
            continue
        if "..." in params_str:
            continue
        if ret_type == "void":
            stubs.append(f"    {line.rstrip(';')} {{}}")
        elif ret_type in ("boolean",):
            stubs.append(f"    {line.rstrip(';')} {{ return false; }}")
        elif ret_type in ("int","long","double","float"):
            stubs.append(f"    {line.rstrip(';')} {{ return 0; }}")
        else:
            stubs.append(f"    {line.rstrip(';')} {{ return null; }}")
    return "\n".join(stubs)


def _extract_method_name(method_source):
    m = re.search(r"(?:public|private|protected|static)?\s*\w+\s+(\w+)\s*\(", method_source)
    return m.group(1) if m else ""


def _parse_return_type(method_stmt):
    m = re.search(r"(?:public|private|protected|static|\s)*\s+(\S+)\s+\w+\s*\(", method_stmt)
    if m:
        rt = m.group(1)
        if rt in ("public","private","protected","static"):
            return "void"
        return rt
    return "void"


def _parse_param_types(method_stmt):
    m = re.search(r"\(([^)]*)\)", method_stmt)
    if not m:
        return []
    params_str = m.group(1).strip()
    if not params_str:
        return []
    params = []
    for p in params_str.split(","):
        p = p.strip()
        if not p:
            continue
        parts = p.split()
        clean = [x for x in parts if x not in ("final",) and not x.startswith("@")]
        if clean:
            params.append(clean[0])
    return params


def load_problem(project_num: str) -> Optional[dict]:
    with open(D4J_DESC_JSON, "r", encoding="utf-8") as f:
        data = json.load(f)
    entry = None
    for item in data:
        um = item["Under_test_method"]
        if um["project_num"] == project_num:
            entry = item
            break
    if entry is None:
        return None

    um = entry["Under_test_method"]
    class_name = um["Class_name"]
    method_name = um["Method_name"]
    spec_summary = um.get("Summary", "")
    method_body = um.get("Method_body", "")
    correct_method = um.get("correct_method", "")
    project_path = um.get("project_path", "")
    sub_project = um.get("sub_project_name", "")
    target_class = um.get("target_class", "")
    package_name = _extract_package(target_class) if target_class else "defects4j"
    imports = um.get("all_Import_statements") or []
    class_decl = um.get("Class_declaration", f"public class {class_name}")
    fields = um.get("all_field_declaration") or []
    constructors = um.get("constructors", "")
    all_sigs = um.get("all_method_signature", "")
    method_stmt = um.get("Method_statement", method_body.split("\n")[0] if method_body else "")
    if correct_method:
        first_line = correct_method.strip().split("\n")[0]
        if first_line:
            method_stmt = first_line

    buggy_src, correct_src = _build_full_class(
        imports, class_decl, fields, constructors, all_sigs,
        method_body, correct_method, package_name, class_name,
    )
    return_type = _parse_return_type(method_stmt)
    param_types = _parse_param_types(method_stmt)

    return {
        "name": project_num,
        "method_name": method_name,
        "project_num": project_num,
        "sub_project_name": sub_project,
        "class_name": class_name,
        "package_name": package_name,
        "target_class": target_class,
        "spec_summary": spec_summary,
        "put_code": buggy_src,
        "correct_code": correct_src,
        "method_body": method_body,
        "correct_method_body": correct_method,
        "func_signature": method_stmt,
        "return_type": return_type,
        "param_types": param_types,
        "project_path": project_path,
        "test_cases": [],
    }
