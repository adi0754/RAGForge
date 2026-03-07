"""LLM API 封装"""

from __future__ import annotations

import httpx

from raglab.http_retry import retry_request


class LLMClient:
    """OpenAI 兼容的 LLM API 客户端"""

    def __init__(
        self,
        base_url: str,
        api_key: str,
        model: str,
        temperature: float = 0.0,
        max_tokens: int = 1024,
        timeout: float = 120.0,
        max_retries: int = 8,
    ):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key.strip()
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.timeout = timeout
        self.max_retries = max_retries

    def generate(self, prompt: str, context: str = "", system: str = "") -> str:
        """
        生成回答。

        Args:
            prompt: 用户问题
            context: 检索到的上下文
            system: 系统提示词

        Returns:
            生成的回答文本
        """
        messages = self._format_messages(prompt, context, system)
        headers = self._build_headers()
        url = f"{self.base_url}/chat/completions"

        with httpx.Client(timeout=self.timeout) as client:

            def do_request() -> httpx.Response:
                return client.post(
                    url,
                    headers=headers,
                    json={
                        "model": self.model,
                        "messages": messages,
                        "temperature": self.temperature,
                        "max_tokens": self.max_tokens,
                    },
                )

            response = retry_request(do_request, max_retries=self.max_retries, logger_name="LLM")
            data = response.json()

        return data["choices"][0]["message"]["content"]

    def _format_messages(self, prompt: str, context: str = "", system: str = "") -> list[dict]:
        messages: list[dict] = []

        if system:
            messages.append({"role": "system", "content": system})

        user_content = prompt
        if context:
            user_content = f"参考资料：\n{context}\n\n问题：{prompt}"

        messages.append({"role": "user", "content": user_content})
        return messages

    def _build_headers(self) -> dict[str, str]:
        """构造请求 headers。"""
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers


def create_llm_client() -> LLMClient:
    """从配置创建 LLMClient"""
    from raglab.settings import llm_settings

    return LLMClient(
        base_url=llm_settings.base_url,
        api_key=llm_settings.api_key,
        model=llm_settings.model,
        temperature=llm_settings.temperature,
        max_tokens=llm_settings.max_tokens,
        timeout=llm_settings.timeout,
        max_retries=llm_settings.max_retries,
    )
