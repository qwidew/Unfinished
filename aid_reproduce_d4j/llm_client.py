"""D4J LLM API 封装 — 独立于 aid_reproduce 模块"""
import os
import sys
import time
from typing import Optional

try:
    from openai import OpenAI, APIConnectionError, APIStatusError, APITimeoutError
except ImportError:
    print("❌ openai 库未安装，运行: pip install openai")
    sys.exit(1)

from .config import LLM_API_KEY, LLM_BASE_URL, LLM_MODEL, TEMPERATURE, MAX_RETRIES

_client: Optional[OpenAI] = None


def _get_client() -> OpenAI:
    global _client
    if _client is None:
        print(f"  [LLM 诊断] 初始化客户端:")
        print(f"     base_url = {LLM_BASE_URL}")
        print(f"     api_key  = {LLM_API_KEY[:8]}...{LLM_API_KEY[-4:]}")
        print(f"     model    = {LLM_MODEL}")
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
            print(f"  [LLM] 请求中 (attempt {attempt + 1}/{MAX_RETRIES}) ...", end=" ")
            sys.stdout.flush()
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
            print("OK")
            return content

        except APIConnectionError as e:
            last_error = e
            print(f"\n  ❌ 连接错误 (attempt {attempt + 1}): {e}")
            if hasattr(e, 'message'):
                print(f"     消息: {e.message}")
            if hasattr(e, '__cause__') and e.__cause__:
                print(f"     原因: {e.__cause__}")
            if attempt < MAX_RETRIES - 1:
                sleep_time = 2 ** attempt
                print(f"     等待 {sleep_time}s 后重试...")
                time.sleep(sleep_time)

        except APITimeoutError as e:
            last_error = e
            print(f"\n  ❌ 超时 (attempt {attempt + 1}): {e}")
            if attempt < MAX_RETRIES - 1:
                sleep_time = 2 ** attempt
                print(f"     等待 {sleep_time}s 后重试...")
                time.sleep(sleep_time)

        except APIStatusError as e:
            last_error = e
            print(f"\n  ❌ API 错误 (attempt {attempt + 1}): {e}")
            if e.response:
                print(f"     状态码: {e.response.status_code}")
                print(f"     响应: {e.response.text[:200]}")
            raise  # 不重试 4xx/5xx

        except Exception as e:
            last_error = e
            print(f"\n  ❌ 未知错误 (attempt {attempt + 1}): {type(e).__name__}: {e}")
            if attempt < MAX_RETRIES - 1:
                sleep_time = 2 ** attempt
                print(f"     等待 {sleep_time}s 后重试...")
                time.sleep(sleep_time)
            continue

    raise RuntimeError(f"LLM 调用失败（{MAX_RETRIES} 次重试后）: {last_error}")


def extract_code(text: str) -> str:
    """从 LLM 回复中提取代码。

    优先提取 ``` ... ``` 代码块（去除标记语言标签），
    如无代码块则返回原文（去除首尾空白）。
    """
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

    return text.strip()
