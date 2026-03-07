"""FAISS 索引构建"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Callable

import faiss
import numpy as np
from tqdm import tqdm


class FaissIndex:
    """FAISS 索引封装"""

    def __init__(self, index: faiss.Index, docstore: dict[str, dict], dimension: int):
        self.index = index
        self.docstore = docstore
        self.dimension = dimension

    @classmethod
    def from_vectors(
        cls,
        vectors: np.ndarray,
        docstore: dict[str, dict],
        dimension: int,
    ) -> "FaissIndex":
        """从向量数组创建索引"""
        vectors = np.asarray(vectors, dtype=np.float32)
        if vectors.ndim != 2 or vectors.shape[1] != dimension:
            raise ValueError(f"vectors must be (n,{dimension}), got {vectors.shape}")

        index = faiss.IndexFlatIP(dimension)
        faiss.normalize_L2(vectors)
        index.add(vectors)
        return cls(index, docstore, dimension)

    @classmethod
    def load(cls, index_dir: Path) -> "FaissIndex":
        """从文件加载索引"""
        index = faiss.read_index(str(index_dir / "faiss.index"))
        with open(index_dir / "docstore.json", encoding="utf-8") as f:
            docstore = json.load(f)

        return cls(index, docstore, index.d)

    def save(self, index_dir: Path) -> None:
        """保存索引到文件"""
        index_dir.mkdir(parents=True, exist_ok=True)
        faiss.write_index(self.index, str(index_dir / "faiss.index"))
        with open(index_dir / "docstore.json", "w", encoding="utf-8") as f:
            json.dump(self.docstore, f, ensure_ascii=False, indent=2)

    def search(self, query_vectors: np.ndarray, top_k: int = 10) -> list[dict]:
        """
        搜索最相似的文档。

        Args:
            query_vectors: 查询向量 (n_queries, dimension)
            top_k: 返回数量

        Returns:
            [{text, doc_id, score, chunk_id, metadata}, ...]
        """
        query_vectors = np.asarray(query_vectors, dtype=np.float32)
        if query_vectors.ndim == 1:
            query_vectors = query_vectors.reshape(1, -1)
        if query_vectors.ndim != 2 or query_vectors.shape[1] != self.dimension:
            raise ValueError(
                f"query_vectors must be (n,{self.dimension}), got {query_vectors.shape}"
            )

        faiss.normalize_L2(query_vectors)
        scores, indices = self.index.search(query_vectors, top_k)

        results: list[dict] = []
        for score, idx in zip(scores[0], indices[0]):
            if idx < 0:
                continue
            chunk_id = str(idx)
            if chunk_id not in self.docstore:
                continue
            doc = dict(self.docstore[chunk_id])
            doc["score"] = float(score)
            doc["chunk_id"] = chunk_id
            results.append(doc)

        return results


def build_faiss_index(
    docs_file: Path,
    index_dir: Path,
    embed_fn: Callable[[list[str]], list[list[float]]],
    chunk_fn: Callable[[str], list[str]],
    dimension: int,
    batch_size: int = 32,
) -> FaissIndex:
    """
    从文档构建 FAISS 索引。

    Args:
        docs_file: 输入 JSONL 文件
        index_dir: 索引输出目录
        embed_fn: Embedding 函数
        chunk_fn: Chunking 函数
        dimension: 向量维度
        batch_size: 批处理大小

    Returns:
        构建好的 FaissIndex
    """
    chunks: list[str] = []
    docstore: dict[str, dict] = {}
    chunk_id = 0

    with open(docs_file, encoding="utf-8") as f:
        for line in tqdm(f, desc="Processing documents"):
            if not line.strip():
                continue
            doc = json.loads(line)
            for chunk_text in chunk_fn(doc.get("text", "")):
                docstore[str(chunk_id)] = {
                    "text": chunk_text,
                    "doc_id": doc.get("id", ""),
                    "metadata": doc.get("metadata", {}),
                }
                chunks.append(chunk_text)
                chunk_id += 1

    all_vectors: list[list[float]] = []
    for i in tqdm(range(0, len(chunks), batch_size), desc="Embedding"):
        batch = chunks[i : i + batch_size]
        batch_vectors = embed_fn(batch)
        if len(batch_vectors) != len(batch):
            raise RuntimeError(
                f"Embedding batch mismatch: sent {len(batch)} chunks "
                f"(offset {i}), got {len(batch_vectors)} vectors back"
            )
        all_vectors.extend(batch_vectors)

    if len(all_vectors) != len(chunks):
        raise RuntimeError(
            f"Vector/docstore mismatch: {len(all_vectors)} vectors "
            f"vs {len(chunks)} chunks"
        )

    vectors_array = np.asarray(all_vectors, dtype=np.float32)
    index = FaissIndex.from_vectors(vectors_array, docstore, dimension)
    index.save(index_dir)
    return index
