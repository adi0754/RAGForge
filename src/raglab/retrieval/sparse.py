"""Sparse (BM25) 检索。

知识点总览：
- 稀疏检索依赖倒排索引和词级特征，对“关键词匹配”和“长尾实体”非常敏感。
- 与 Dense 检索相比，Sparse 通常更容易解释（可以看到触发的 term 和权重）。
- 在工程实践中，常见模式是：Sparse/Dense 作为候选召回，再加 rerank 模型做重排。
"""

from __future__ import annotations

from raglab.indexing.bm25 import BM25Index


class SparseRetriever:
    """基于 BM25 的稀疏检索器。

    这里主要是对 `BM25Index` 做一层非常薄的封装，使其接口风格与 `DenseRetriever` 保持一致。
    """

    def __init__(self, index: BM25Index):
        self.index = index

    def search(self, query: str, top_k: int = 10) -> list[dict]:
        """BM25 检索。

        Args:
            query: 查询文本
            top_k: 返回数量

        Returns:
            [{id, text, score}, ...]

        知识点：
        - 与 Dense 不同，这里的 score 是 BM25 相关性分数（基于词频和文档统计）
        - 在 Hybrid 场景中，可以把 `id` 字段映射为统一的 `doc_id`，方便后续融合
        """
        return self.index.search(query, top_k=top_k)
