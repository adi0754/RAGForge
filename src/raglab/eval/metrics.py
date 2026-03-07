"""评测指标计算。

本文件实现经典的信息检索评测指标：
- **Recall@K（前 K 个召回率）**：关注“相关文档有没有被找回来”，不关心排序。
- **MRR（Mean Reciprocal Rank，平均倒数排名）**：关注“第一个相关文档排在多前面”，体现排序质量。

这些指标是后续调参和比较不同检索器（Dense / Sparse / Hybrid）的基础知识点。
"""

from __future__ import annotations


def recall_at_k(relevant: list[str], retrieved: list[str], k: int) -> float:
    """计算 Recall@K。

    知识点：
    - **Recall（召回率）** = 被检索到的相关文档数 / 全部相关文档数
    - 这里只看前 K 个检索结果，因此叫 Recall@K
    - 为了避免重复统计，使用 `set` 去重
    """
    if not relevant:
        return 0.0

    # 取前 K 个检索结果，并用 set 去重，避免重复 doc_id 影响统计
    top_k = set(retrieved[:k])
    # 计算“前 K 个检索结果”与“标注的相关文档”之间交集的大小，即命中的相关文档数
    hits = len(top_k & set(relevant))
    return hits / len(set(relevant))


def mean_reciprocal_rank(relevant: list[str], retrieved: list[str]) -> float:
    """计算一条查询的 MRR（单条时就是 RR）。

    知识点：
    - **RR（Reciprocal Rank，倒数排名）** = 1 / 第一个相关文档的排名
    - 如果第 1 个结果就是相关文档，则 RR = 1.0；第 10 个才出现相关文档，则 RR = 0.1
    - **MRR（平均倒数排名）** 通常是对多条查询求平均，这里由上层调用汇总
    - 优点：同时兼顾“是否命中”和“命中的位置”
    """
    relevant_set = set(relevant)
    for rank, doc_id in enumerate(retrieved, start=1):
        if doc_id in relevant_set:
            return 1.0 / rank
    return 0.0
