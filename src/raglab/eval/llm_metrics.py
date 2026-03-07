"""LLM-as-Judge 答案质量评测指标。

使用 LLM 对 RAG 生成的答案进行质量评估：
- **Faithfulness（忠实度）**：答案是否只基于参考资料，没有编造
- **Relevance（相关度）**：答案是否切题回答了问题

评分均为 0.0~1.0，由 LLM 输出 0/1/2 后归一化。
"""

from __future__ import annotations

from raglab.generation.llm import LLMClient

FAITHFULNESS_PROMPT = """你是一个严格的评估助手。请评估以下回答是否忠实于提供的参考资料。

参考资料：
{context}

问题：{question}

回答：{answer}

忠实度评分标准：
- 0：回答包含参考资料中没有的信息（编造/幻觉）
- 1：回答大部分忠实，但有少量无法从参考资料确认的推断
- 2：回答完全基于参考资料，没有编造任何信息

请只输出一个数字（0、1 或 2）。"""

RELEVANCE_PROMPT = """你是一个严格的评估助手。请评估以下回答是否切题地回答了问题。

问题：{question}

回答：{answer}

相关度评分标准：
- 0：回答没有回答问题，或完全离题
- 1：回答部分相关，但未完整回答问题
- 2：回答直接且完整地回答了问题

请只输出一个数字（0、1 或 2）。"""


def score_faithfulness(
    question: str, answer: str, context: str, llm: LLMClient
) -> float:
    """评估答案对上下文的忠实度。返回 0.0~1.0。"""
    prompt = FAITHFULNESS_PROMPT.format(
        context=context, question=question, answer=answer
    )
    raw = llm.generate(prompt).strip()
    return _parse_score(raw)


def score_relevance(question: str, answer: str, llm: LLMClient) -> float:
    """评估答案对问题的相关度。返回 0.0~1.0。"""
    prompt = RELEVANCE_PROMPT.format(question=question, answer=answer)
    raw = llm.generate(prompt).strip()
    return _parse_score(raw)


def _parse_score(raw: str) -> float:
    """从 LLM 输出中解析 0/1/2 评分，归一化到 0.0~1.0。"""
    for char in raw:
        if char in "012":
            return int(char) / 2.0
    return 0.0
