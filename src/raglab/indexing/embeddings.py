"""Embedding API 封装"""

from __future__ import annotations

from typing import Iterator

import httpx

from raglab.http_retry import retry_request


class EmbeddingClient:
    """OpenAI 兼容的 Embedding API 客户端"""

    def __init__(
        self,
        base_url: str,
        api_key: str,
        model: str,
        batch_size: int = 32,
        dimension: int = 1536,
        timeout: float = 60.0,
        max_retries: int = 8,
    ):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key.strip()
        self.model = model
        self.batch_size = batch_size
        self.dimension = dimension
        self.timeout = timeout
        self.max_retries = max_retries

    def embed(self, texts: list[str]) -> list[list[float]]:
        """
        获取文本的 embedding 向量。

        Args:
            texts: 文本列表

        Returns:
            embedding 向量列表
        """
        all_embeddings: list[list[float]] = []
        for batch in self._make_batches(texts):
            all_embeddings.extend(self._embed_batch(batch))
        return all_embeddings

    def embed_single(self, text: str) -> list[float]:
        """获取单个文本的 embedding"""
        return self.embed([text])[0]

    def _embed_batch(self, texts: list[str]) -> list[list[float]]:
        """调用 API 获取一批文本的 embedding"""
        headers = self._build_headers()

        with httpx.Client(timeout=self.timeout) as client:

            def do_request() -> httpx.Response:
                return client.post(
                    f"{self.base_url}/embeddings",
                    headers=headers,
                    json={"model": self.model, "input": texts},
                )

            response = retry_request(
                do_request,
                max_retries=self.max_retries,
                logger_name="Embedding",
            )
            data = response.json()

        items = list(data.get("data") or [])
        if items and all(isinstance(it, dict) and "index" in it for it in items):
            items.sort(key=lambda x: x["index"])
        return [item["embedding"] for item in items]

    def _build_headers(self) -> dict[str, str]:
        """
        构造请求 headers。

        注意：当 api_key 为空时，不应发送 `Authorization: Bearer `（会触发 httpx/h11 的协议错误）。
        """
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers

    def _make_batches(self, texts: list[str]) -> Iterator[list[str]]:
        """将文本列表分批"""
        for i in range(0, len(texts), self.batch_size):
            yield texts[i : i + self.batch_size]


def create_embedding_client() -> EmbeddingClient:
    """从配置创建 EmbeddingClient"""
    from raglab.settings import embed_settings

    return EmbeddingClient(
        base_url=embed_settings.base_url,
        api_key=embed_settings.api_key,
        model=embed_settings.model,
        batch_size=embed_settings.batch_size,
        dimension=embed_settings.dimension,
        timeout=embed_settings.timeout,
        max_retries=embed_settings.max_retries,
    )
