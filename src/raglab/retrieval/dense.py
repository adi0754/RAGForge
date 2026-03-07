"""Dense (向量) 检索"""

from __future__ import annotations

import numpy as np

from raglab.indexing.build_faiss import FaissIndex
from raglab.indexing.embeddings import EmbeddingClient


class DenseRetriever:
    """基于向量的稠密检索器"""

    def __init__(self, index: FaissIndex, embed_client: EmbeddingClient):
        self.index = index
        self.embed_client = embed_client

    def search(self, query: str, top_k: int = 10) -> list[dict]:
        """
        向量检索。

        Args:
            query: 查询文本
            top_k: 返回数量

        Returns:
            [{text, score, doc_id, chunk_id, metadata}, ...]
        """
        query_vec = self.embed_client.embed_single(query)
        query_vec = np.asarray([query_vec], dtype=np.float32)
        return self.index.search(query_vec, top_k=top_k)
