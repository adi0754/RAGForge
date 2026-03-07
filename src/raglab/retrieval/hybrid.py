"""Hybrid 检索 + 多路融合。

本模块实现混合检索（Dense + Sparse）并将多路结果用**多路融合**合并为一路排序；
多路融合的本实现采用 **RRF（Reciprocal Rank Fusion，倒数排名融合）** 算法。

知识点总览：
- **Dense 检索**：将文本编码为向量（Embedding），用相似度搜索最相近的向量。
- **Sparse/BM25 检索**：基于词频（TF）、逆文档频率（IDF）和文档长度归一化的传统检索方法。
- **Hybrid 检索**：将 Dense + Sparse 的结果融合，兼顾语义匹配与关键词匹配。
- **多路融合**：把多路检索结果合并成一路排序的统称；本实现采用 **RRF（倒数排名融合）**，只依赖“排名”，不依赖绝对分数，对不同分值尺度更鲁棒。
"""

from __future__ import annotations

from collections import defaultdict
from typing import Optional

from .dense import DenseRetriever
from .sparse import SparseRetriever


def reciprocal_rank_fusion(
    result_lists: list[list[dict]],
    k: int = 60,
    id_key: str = "doc_id",
) -> list[dict]:
    """多路融合：将多路检索结果合并为一路排序（本实现采用 RRF / 倒数排名融合）。

    知识点：
    - **多路融合**即融合多路检索结果；这里用 RRF（Reciprocal Rank Fusion，倒数排名融合）实现。
    - 假设同一文档在不同检索器中的排名为 rank_i，**RRF 分数公式**：RRF(doc) = Σ 1 / (k + rank_i)，k 为平滑常数。
    - rank 越小（排名越靠前），贡献越大；同时不会被个别极端排名主导。
    - 相比直接平均分数，RRF 对不同分值尺度更鲁棒，常用于多路检索或重排结果的融合。
    """
    # rrf_scores 用于累积每个文档的 RRF 分数；key 为文档 id，value 为累计分数
    rrf_scores: dict[str, float] = defaultdict(float)
    # doc_cache 缓存原始文档信息，避免只保留分数丢失其他字段
    doc_cache: dict[str, dict] = {}

    for results in result_lists:
        for rank, doc in enumerate(results, start=1):
            doc_id = doc.get(id_key) or doc.get("id")
            if not doc_id:
                continue
            # RRF 核心：用 1 / (k + rank) 作为该检索通道对该文档的贡献
            rrf_scores[str(doc_id)] += 1.0 / (k + rank)
            if str(doc_id) not in doc_cache:
                doc_cache[str(doc_id)] = dict(doc)

    # 按 RRF 分数从高到低排序文档 id
    sorted_ids = sorted(rrf_scores.keys(), key=lambda x: rrf_scores[x], reverse=True)

    fused: list[dict] = []
    for doc_id in sorted_ids:
        doc = dict(doc_cache[doc_id])
        # 将最终 RRF 分数写回结果，便于后续调试与分析
        doc["rrf_score"] = rrf_scores[doc_id]
        fused.append(doc)

    return fused


class HybridRetriever:
    """混合检索器：Dense + Sparse，多路融合（本实现采用 RRF / 倒数排名融合）。

    知识点：
    - **为什么做 Hybrid？**
      - Dense 擅长语义相似（同义改写、意译），但对专有名词、数字、代码等精确匹配可能漏检。
      - Sparse/BM25 擅长关键词和字面匹配，对长尾实体、拼写变体不敏感。
      - 将两路结果做多路融合（本实现用 RRF），可以在不训练的情况下同时利用两种优势。
    - **调用流程**：先分别用 Dense、Sparse 各取 top_k 条，再对两路结果做多路融合（RRF）排序，最后取 final_top_k。
    - **sparse_retriever 可选**：传 None 时退化为“仅 Dense + 单路”（仍可用同一接口，便于 A/B 对比）。
    """

    def __init__(
        self,
        dense_retriever: DenseRetriever,
        sparse_retriever: Optional[SparseRetriever] = None,
        rrf_k: int = 60,
    ):
        """初始化混合检索器。

        Args:
            dense_retriever: 向量检索器，必选。
            sparse_retriever: BM25 检索器，可选；为 None 时仅使用 Dense 结果。
            rrf_k: 多路融合（RRF）公式中的平滑常数 k，越大则排名靠后的文档权重衰减越慢，常用 60。
        """
        self.dense_retriever = dense_retriever
        self.sparse_retriever = sparse_retriever
        self.rrf_k = rrf_k

    def search(
        self,
        query: str,
        dense_top_k: int = 20,
        sparse_top_k: int = 20,
        final_top_k: int = 10,
    ) -> list[dict]:
        """执行混合检索并返回融合后的 top 结果。

        Args:
            query: 用户查询文本。
            dense_top_k: Dense 通道召回的条数（融合前）。
            sparse_top_k: Sparse 通道召回的条数（融合前）。
            final_top_k: 融合后最终返回的条数。

        Returns:
            按多路融合（RRF）分数排序的文档列表，每条含 text、score/doc_id、rrf_score 等字段。

        知识点：
        - dense_top_k / sparse_top_k 可以大于 final_top_k，先“多召回”再“融合截断”，提高命中相关文档的概率。
        - Sparse 结果中若无 doc_id 则用 id 补全，以与 Dense 结果和 RRF 的 id_key 一致。
        """
        result_lists: list[list[dict]] = []

        dense_results = self.dense_retriever.search(query, top_k=dense_top_k)
        result_lists.append(dense_results)

        if self.sparse_retriever:
            sparse_results = self.sparse_retriever.search(query, top_k=sparse_top_k)
            # 统一字段名：Sparse 返回 id，RRF 按 doc_id 聚合，这里补齐 doc_id
            for r in sparse_results:
                if "id" in r and "doc_id" not in r:
                    r["doc_id"] = r["id"]
            result_lists.append(sparse_results)

        fused = reciprocal_rank_fusion(result_lists, k=self.rrf_k)
        return fused[:final_top_k]
