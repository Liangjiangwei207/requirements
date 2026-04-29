"""
LLM 客户端 - 统一大模型调用接口
支持 OpenAI 兼容 API（DeepSeek / 智谱 / Ollama 等）
"""
import os
from openai import OpenAI
from .config import OPENAI_API_KEY, OPENAI_BASE_URL, OPENAI_MODEL


class LLMClient:
    """统一的 LLM 调用客户端"""

    def __init__(self, api_key: str = None, base_url: str = None, model: str = None):
        self.api_key = api_key or OPENAI_API_KEY or os.environ.get("OPENAI_API_KEY", "")
        self.base_url = base_url or OPENAI_BASE_URL or os.environ.get("OPENAI_BASE_URL", "")
        self.model = model or OPENAI_MODEL

        if not self.api_key:
            print("[警告] 未配置 API Key，LLM 功能将不可用。请在 config.py 或环境变量中设置。")

        self.client = OpenAI(
            api_key=self.api_key,
            base_url=self.base_url if self.base_url else None,
        )

    def chat(self, messages: list, temperature: float = 0.7, max_tokens: int = 4096) -> str:
        """
        发送对话请求
        :param messages: [{"role": "system/user/assistant", "content": "..."}]
        :param temperature: 创造性程度 0-1
        :param max_tokens: 最大生成 token 数
        :return: 模型回复文本
        """
        if not self.api_key:
            return "[错误] 未配置 API Key，无法调用 LLM。"

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            return f"[LLM 调用失败] {e}"

    def structured_output(self, system_prompt: str, user_prompt: str,
                          response_format: dict = None) -> str:
        """
        结构化输出（JSON 模式）
        """
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]

        kwargs = {
            "model": self.model,
            "messages": messages,
            "temperature": 0.3,
        }

        if response_format:
            kwargs["response_format"] = response_format

        try:
            response = self.client.chat.completions.create(**kwargs)
            return response.choices[0].message.content.strip()
        except Exception as e:
            return f"[结构化输出失败] {e}"
