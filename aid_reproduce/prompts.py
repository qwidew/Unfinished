"""加载并适配 PromptTemplates/ → Java 版本

根据用户要求（"全部用desc"），description 部分使用 Desc.json 的 Summary。
"""
import os

from .config import PROMPT_DIR


def _load_template(name: str) -> str:
    """从 PromptTemplates/ 加载一个模板文件"""
    path = os.path.join(PROMPT_DIR, name)
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def _adapt_to_java(system_prompt: str) -> str:
    """将 Python 导向的 system prompt 适配为 Java"""
    sp = system_prompt.replace("Python function", "Java method")
    # LLM 容易只输出方法体，缺少 class 包裹 → 明确要求完整类
    sp += (
        "\n\n**IMPORTANT**: The PUT is a complete Java class (e.g., `public class GCD { ... }`). "
        "You must reply with the **complete Java class** including the `package java_programs;` declaration "
        "and the class wrapper, NOT just the method body."
    )
    return sp


def build_variant_prompt(spec_summary: str, put_code: str) -> tuple:
    """构建组件①的 Prompt（PUT-guided program generation）。

    对应论文 Figure 3 + PromptTemplates/genprog_tc_sys + genprog_tc_usr。

    返回:
        (system_prompt, user_prompt)
    """
    sys_raw = _load_template("genprog_tc_sys")
    sys_prompt = _adapt_to_java(sys_raw)

    usr_raw = _load_template("genprog_tc_usr")
    # 替换占位符：将 desc + 代码合并为 Function and Docstring
    function_and_docstring = (
        f"/**\n * {spec_summary}\n */\n"
        f"{put_code}"
    )
    usr_prompt = usr_raw.replace("{function_and_docstring}", function_and_docstring)

    return sys_prompt, usr_prompt


def build_generator_prompt(spec_summary: str, func_signature: str) -> tuple:
    """构建组件②的 Prompt（Generator-based input generation）。

    对应论文 Figure 4 + PromptTemplates/geninput_generator_sys + geninput_usr。

    返回:
        (system_prompt, user_prompt)
    """
    sys_prompt = _load_template("geninput_generator_sys")

    usr_raw = _load_template("geninput_usr")
    function_and_docstring = (
        f"/**\n * {spec_summary}\n */\n"
        f"{func_signature}"
    )
    usr_prompt = usr_raw.replace("{function_and_docstring}", function_and_docstring)

    return sys_prompt, usr_prompt


def build_direct_input_prompt(spec_summary: str, func_signature: str) -> tuple:
    """构建 DPP 基线的 Prompt（直接生成输入）。

    对应 PromptTemplates/geninput_direct_sys + geninput_usr。
    """
    sys_prompt = _load_template("geninput_direct_sys")
    usr_raw = _load_template("geninput_usr")
    function_and_docstring = (
        f"/**\n * {spec_summary}\n */\n"
        f"{func_signature}"
    )
    usr_prompt = usr_raw.replace("{function_and_docstring}", function_and_docstring)
    return sys_prompt, usr_prompt


def build_dfp_program_prompt(spec_summary: str, func_signature: str) -> tuple:
    """构建 DPP 基线（仅从规约生成程序）。

    对应 PromptTemplates/genprog_dfp_sys + genprog_dfp_usr。
    """
    sys_prompt = _load_template("genprog_dfp_sys")
    usr_raw = _load_template("genprog_dfp_usr")
    signature_and_doctoring = (
        f"/**\n * {spec_summary}\n */\n"
        f"{func_signature}"
    )
    usr_prompt = usr_raw.replace("{signature_and_doctoring}", signature_and_doctoring)
    return sys_prompt, usr_prompt


def build_testcase_prompt(spec_summary: str, func_signature: str) -> tuple:
    """构建 CHAT 基线的 Prompt（直接生成测试用例）。

    对应 PromptTemplates/geninput_testcase_sys + geninput_usr。
    """
    sys_prompt = _load_template("geninput_testcase_sys")
    usr_raw = _load_template("geninput_usr")
    function_and_docstring = (
        f"/**\n * {spec_summary}\n */\n"
        f"{func_signature}"
    )
    usr_prompt = usr_raw.replace("{function_and_docstring}", function_and_docstring)
    return sys_prompt, usr_prompt
