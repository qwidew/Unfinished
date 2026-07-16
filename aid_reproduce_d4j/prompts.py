"""D4J Prompt 构建 — 完全独立，使用 D4J 项目包名"""
import os

from .config import BASE_DIR, PROMPT_DIR


def _load_template(name: str) -> str:
    path = os.path.join(PROMPT_DIR, name)
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def build_variant_prompt(spec_summary: str, put_code: str,
                         package_name: str = "") -> tuple:
    """构建组件①的 Prompt（PUT-guided program generation）。

    package_name 为 D4J 项目的实际包名（如 org.apache.commons.lang3），
    传空则不加 package 声明。
    """
    sys_raw = _load_template("genprog_tc_sys")
    sys_prompt = sys_raw.replace("Python function", "Java method")

    pkg_line = f"package {package_name};" if package_name else ""
    sys_prompt += (
        "\n\n**IMPORTANT**: The PUT is a complete Java class. "
        f"You must reply with the **complete Java class** "
        f"{'including the `' + pkg_line + '` declaration and ' if pkg_line else ''}"
        "the class wrapper, NOT just the method body."
    )

    usr_raw = _load_template("genprog_tc_usr")
    function_and_docstring = (
        f"/**\n * {spec_summary}\n */\n"
        f"{put_code}"
    )
    usr_prompt = usr_raw.replace("{function_and_docstring}", function_and_docstring)

    return sys_prompt, usr_prompt


def build_generator_prompt(spec_summary: str, func_signature: str) -> tuple:
    """构建组件②的 Prompt（Generator-based input generation）。"""
    sys_prompt = _load_template("geninput_generator_sys")
    usr_raw = _load_template("geninput_usr")
    function_and_docstring = (
        f"/**\n * {spec_summary}\n */\n"
        f"{func_signature}"
    )
    usr_prompt = usr_raw.replace("{function_and_docstring}", function_and_docstring)
    return sys_prompt, usr_prompt


def build_direct_input_prompt(spec_summary: str, func_signature: str) -> tuple:
    """构建 DPP 基线的 Prompt（直接生成输入）。"""
    sys_prompt = _load_template("geninput_direct_sys")
    usr_raw = _load_template("geninput_usr")
    function_and_docstring = (
        f"/**\n * {spec_summary}\n */\n"
        f"{func_signature}"
    )
    usr_prompt = usr_raw.replace("{function_and_docstring}", function_and_docstring)
    return sys_prompt, usr_prompt
