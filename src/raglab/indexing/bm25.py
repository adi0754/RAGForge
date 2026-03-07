"""BM25 稀疏索引。

知识点总览：
- **稀疏表示（Sparse Representation）**：用"词 -> 权重"的方式表示文本，多数维度为 0。
- **BM25**：经典的基于词频 TF、逆文档频率 IDF 和长度归一化的打分公式，是信息检索的基础算法之一。
- 在 RAG 系统中，BM25 常作为基线检索器或与向量检索做 Hybrid 融合。
"""

from __future__ import annotations

import pickle
import re
from pathlib import Path

from rank_bm25 import BM25Okapi


class BM25Index:
    """BM25 索引封装。

    这里对第三方库 `rank_bm25.BM25Okapi` 进行了一层包装：
    - 负责将输入文档转成 tokens（见 `_tokenize`）
    - 保存原始文档结构（id, text, 其他字段）
    - 对外暴露统一的 `search` / `save` / `load` 接口，便于在 RAG pipeline 中复用
    """

    def __init__(self, bm25: BM25Okapi, documents: list[dict]):
        self.bm25 = bm25
        self.documents = documents

    @classmethod
    def from_documents(cls, documents: list[dict]) -> "BM25Index":
        """从文档列表构建 BM25 索引。

        Args:
            documents: [{"id": ..., "text": ...}, ...]

        知识点：
        - BM25 接收的是“分词后的语料”，因此先调用 `_tokenize` 做简单分词。
        - 这里不关心文档的其他字段，但会在 `search` 阶段把原始字典一起返回。
        """
        tokenized_corpus = [_tokenize(doc.get("text", "")) for doc in documents]
        bm25 = BM25Okapi(tokenized_corpus)
        return cls(bm25, documents)

    def search(self, query: str, top_k: int = 10) -> list[dict]:
        """搜索最相关的文档。

        返回结构：
            [{id, text, score, ...}, ...]

        知识点：
        - `get_scores` 会对每个文档计算一个相关性分数（BM25 打分）
        - 这里用 `argsort` 取 top_k 的索引，再按分数从高到低排列
        """
        tokenized_query = _tokenize(query)
        scores = self.bm25.get_scores(tokenized_query)

        top_indices = scores.argsort()[-top_k:][::-1]

        results: list[dict] = []
        for idx in top_indices:
            doc = dict(self.documents[int(idx)])
            doc["score"] = float(scores[idx])
            results.append(doc)

        return results

    def save(self, path: Path) -> None:
        """保存索引到文件"""
        with open(path, "wb") as f:
            pickle.dump({"bm25": self.bm25, "documents": self.documents}, f)

    @classmethod
    def load(cls, path: Path) -> "BM25Index":
        """从文件加载索引"""
        with open(path, "rb") as f:
            data = pickle.load(f)
        return cls(data["bm25"], data["documents"])


def _tokenize(text: str) -> list[str]:
    """简单的中文分词。

    知识点：
    - 为了让 BM25 更好地处理中英文混合，这里做了“字符级 + 二元词 + 单词”混合策略：
        - 如果是中文：拆成单字，同时构造所有相邻的双字（粗糙的 n-gram 分词）
        - 如果是英文：按空格切词，并统一转小写
    - 在真实生产环境中，应使用更专业的中文分词器（如 `jieba`、`thulac` 等），并结合停用词过滤。
    """
    text = re.sub(r"[^\w\s]", " ", text)

    tokens: list[str] = []
    for word in text.split():
        if any("\u4e00" <= c <= "\u9fff" for c in word):
            tokens.extend(list(word))
            for i in range(len(word) - 1):
                tokens.append(word[i : i + 2])
        else:
            tokens.append(word.lower())

    return tokens
