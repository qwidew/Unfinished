"""LLM API 封装 — 支持重试、错误处理、结构化输出提取"""
import time
from typing import Optional

from openai import OpenAI

from .config import LLM_API_KEY, LLM_BASE_URL, LLM_MODEL, TEMPERATURE, MAX_RETRIES


_client: Optional[OpenAI] = None


def _get_client() -> OpenAI:
    global _client
    if _client is None:
        kwargs = {"api_key": LLM_API_KEY}
        if LLM_BASE_URL:
            kwargs["base_url"] = LLM_BASE_URL
        _client = OpenAI(**kwargs)
    return _client


def call_llm(system_prompt: str, user_prompt: str,
             model: str = LLM_MODEL,
             temperature: float = TEMPERATURE) -> str:
    """调用 LLM，返回回复文本。

    自动重试（指数退避），提取并返回代码块内容（如果回复包含代码块）。
    """
    last_error = None
    for attempt in range(MAX_RETRIES):
        try:
            client = _get_client()
            response = client.chat.completions.create(
                model=model,
                temperature=temperature,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            )
            content = response.choices[0].message.content.strip()
            if content is None:
                content = ""
            return content

        except Exception as e:
            last_error = e
            if attempt < MAX_RETRIES - 1:
                sleep_time = 2 ** attempt
                time.sleep(sleep_time)
            continue

    raise RuntimeError(f"LLM 调用失败（{MAX_RETRIES} 次重试后）: {last_error}")


def extract_code(text: str) -> str:
    """从 LLM 回复中提取代码。

    优先提取 ``` ... ``` 代码块（去除标记语言标签），
    如无代码块则返回原文（去除首尾空白）。
    """
    # 尝试提取 ``` 代码块
    lines = text.split("\n")
    in_block = False
    code_lines = []
    for line in lines:
        if line.strip().startswith("```"):
            if in_block:
                in_block = False
            else:
                in_block = True
            continue
        if in_block:
            code_lines.append(line)

    if code_lines:
        return "\n".join(code_lines).strip()

    # 无代码块，直接返回原文
    return text.strip()
