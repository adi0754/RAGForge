"""评测数据格式定义。

评测集采用 JSON Lines：每行一个 EvalQuestion（问题 + 相关文档 id + 是否可回答）。
检索评测只用到 question、relevant_doc_ids、type；端到端评测用 type 区分 answerable/unanswerable 的评判标准
（answerable 未拒答即通过，unanswerable 正确拒答即通过）。
expected_answer 为可选字段，当前评测流程未使用，保留供未来答案匹配评测扩展。

知识点总览：
- **answerable vs unanswerable**：answerable 表示“资料中有答案”，检索评测关心 recall/MRR；unanswerable 表示“资料中无答案”，端到端评测期望模型拒答，is_correct = 是否拒答。
- **relevant_doc_ids**：标注的“相关文档 id”列表，与检索返回的 doc_id 对比可算 Recall@K、MRR；与 EvalResult.retrieved_doc_ids 对应。
"""

from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field


class EvalQuestion(BaseModel):
    """评测集中单条问题的格式：id、问题文本、相关文档 id 列表、是否可回答（answerable/unanswerable）、可选期望答案与分类。"""

    id: str
    question: str
    expected_answer: Optional[str] = None
    relevant_doc_ids: list[str]
    type: Literal["answerable", "unanswerable"]
    category: str = ""


class EvalResult(BaseModel):
    """单条评测结果：检索得到的 doc_id 列表、Recall@5/10、MRR；端到端时还有 answer、is_correct、is_refused、latency_ms。"""

    question_id: str
    question: str
    retrieved_doc_ids: list[str]
    answer: Optional[str] = None

    recall_at_1: float = 0.0
    recall_at_5: float = 0.0
    recall_at_10: float = 0.0
    mrr: float = 0.0

    is_correct: bool = False
    is_refused: bool = False
    latency_ms: float = 0.0

    qe_strategy: str = ""
    qe_queries: list[str] = Field(default_factory=list)
    qe_component_filter: list[str] = Field(default_factory=list)
    qe_used_fallback: bool = False
    prompt_version: str = ""
    llm_model: str = ""
