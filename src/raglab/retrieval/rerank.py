"""Reranker（重排序）API 封装。

检索阶段通常先“多召回”（如 top_k=20），再用**重排序**模型对候选文档精排，
取 top_n 条交给生成模块，在保证召回的前提下提升排序质量。

知识点总览：
- **Rerank（重排序）**：用 Cross-encoder 等模型对 (query, document) 对打相关性分，比 Dense 检索的向量相似度更细粒度。
- **与 Recall 的区别**：Recall（Dense/Sparse/Hybrid）负责“快速召回候选”；Rerank 负责“在候选内精排”，计算量更大，一般只对 top_k 条做。
- **top_n 与 top_k**：检索先取 top_k（如 20），再对这批文档做 rerank，最终返回 top_n（如 5）条给生成模块。
"""

from __future__ import annotations

import httpx

from raglab.http_retry import retry_request


class Reranker:
    """Jina/Cohere 风格的 Reranker API 客户端。

    知识点：
    - 请求体通常为 query + documents 列表，返回按相关性排序的 results，每条带 index 与 relevance_score（本模块写回为 rerank_score）。
    """

    def __init__(
        self,
        base_url: str,
        api_key: str,
        model: str,
        timeout: float = 60.0,
        max_retries: int = 5,
    ):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model
        self.timeout = timeout
        self.max_retries = max_retries

    def rerank(
        self,
        query: str,
        documents: list[dict],
        top_n: int = 5,
        text_key: str = "text",
    ) -> list[dict]:
        """对候选文档做重排序，返回按相关性排序的 top_n 条，并添加 rerank_score 字段。

        Args:
            query: 用户查询。
            documents: 候选文档列表（通常来自检索的 top_k 结果）。
            top_n: 重排序后保留的条数，一般小于 len(documents)。
            text_key: 文档中用于参与重排序的文本字段名。

        Returns:
            重排序后的文档列表，每条增加 rerank_score（相关性分数），顺序从高到低。
        """
        if not documents:
            return []

        texts = [doc.get(text_key, "") for doc in documents]

        with httpx.Client(timeout=self.timeout) as client:

            def do_request() -> httpx.Response:
                return client.post(
                    f"{self.base_url}/rerank",
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": self.model,
                        "query": query,
                        "documents": texts,
                        "top_n": top_n,
                    },
                )

            response = retry_request(
                do_request,
                max_retries=self.max_retries,
                logger_name="Reranker",
            )
            data = response.json()

        results: list[dict] = []
        for item in data.get("results", []):
            idx = item["index"]
            doc = dict(documents[idx])
            doc["rerank_score"] = item.get("relevance_score", 0.0)
            results.append(doc)

        return results


def create_reranker() -> Reranker:
    """从 raglab.settings 的 rerank_settings 创建 Reranker。"""
    from raglab.settings import rerank_settings

    return Reranker(
        base_url=rerank_settings.base_url,
        api_key=rerank_settings.api_key,
        model=rerank_settings.model,
        timeout=rerank_settings.timeout,
        max_retries=rerank_settings.max_retries,
    )
