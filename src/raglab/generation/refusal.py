"""拒答判断逻辑。

当检索结果相关性不足时，RAG 可以选择“拒答”而不是强行生成，避免幻觉或误导用户。
本模块根据检索/重排得到的分数（如 rerank_score 或检索 score）判断是否拒答。

知识点总览：
- **拒答（Refusal）目的**：在“无法从给定资料回答”时明确告知用户，而不是编造答案；可提升可信度与用户体验。
- **threshold 策略**：若最高分低于阈值则拒答，适合“分数已归一化或可比”的场景（如 rerank 的 relevance_score）。
- **margin 策略**：若“最高分与次高分之差”小于 margin 则拒答，表示没有明显最相关文档，适合强调“唯一明确来源”的场景。
"""

from __future__ import annotations

from typing import Literal


class RefusalChecker:
    """拒答检查器：根据分数列表与策略（threshold / margin）判断是否应拒答。"""

    def __init__(
        self,
        strategy: Literal["threshold", "margin"] = "threshold",
        threshold: float = 0.3,
        margin: float = 0.1,
    ):
        self.strategy = strategy
        self.threshold = threshold
        self.margin = margin

    def should_refuse(self, scores: list[float]) -> bool:
        """根据分数列表判断是否拒答：无分数则拒答；否则按 strategy 调用 threshold 或 margin 判断。"""
        if not scores:
            return True

        if self.strategy == "threshold":
            return self._check_threshold(scores)
        if self.strategy == "margin":
            return self._check_margin(scores)
        return False

    def _check_threshold(self, scores: list[float]) -> bool:
        """最高分低于 threshold 则拒答。"""
        return scores[0] < self.threshold

    def _check_margin(self, scores: list[float]) -> bool:
        """最高分与次高分之差小于等于 margin 则拒答；不足两条时退化为 threshold。"""
        if len(scores) < 2:
            return scores[0] < self.threshold
        return (scores[0] - scores[1]) <= self.margin


def get_refusal_message() -> str:
    return (
        "抱歉，我在 Ant Design Vue 文档中没有找到相关信息来回答这个问题。"
        "请尝试换一种方式提问，或者确认问题是否与 Ant Design Vue 相关。"
    )
