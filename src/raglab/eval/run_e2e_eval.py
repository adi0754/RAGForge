"""端到端评测。

与"纯检索评测"不同，端到端评测跑完整 RAG 流程（检索 + 可选拒答 + 生成），
针对每条问题调用 rag_fn(question) 得到 answer、is_refused 等，再根据题目 type（answerable/unanswerable）判断 is_correct：
可回答题答出且未拒答为正确，不可回答题正确拒答为正确。

知识点总览：
- **与检索评测的区别**：检索评测只比较 retrieved_doc_ids 与 relevant_doc_ids（Recall@K、MRR）；端到端还评估最终答案与拒答行为，并汇总 acceptance_rate、refusal_rate、latency 等。
- **rag_fn**：签名为 (question: str) -> dict，需包含 answer、is_refused 等字段，由调用方按当前管线（检索+拒答+生成）组装。
- **judge_fn**（可选）：签名为 (question, answer, contexts) -> dict，返回 {"faithfulness": float, "relevance": float}，用于 LLM-as-judge 答案质量评分。
- **口径说明**：is_correct 不评估答案内容质量。对 answerable 题，is_correct = 未拒答；对 unanswerable 题，is_correct = 正确拒答。
  如需评估答案质量，请使用 judge_fn 参数传入 LLM-as-judge 评分函数（参见 llm_metrics.py）。
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Callable

from tqdm import tqdm

from .dataset_schema import EvalQuestion


def run_e2e_eval(
    eval_file: Path,
    rag_fn: Callable[[str], dict],
    output_file: Path | None = None,
    judge_fn: Callable[[str, str, list[dict]], dict] | None = None,
) -> dict:
    """运行端到端评测：读评测集 -> 对每条问题调用 rag_fn -> 按 type 判断 is_correct -> 汇总 acceptance_rate、refusal_rate、latency 等。

    Args:
        eval_file: 评测数据集文件
        rag_fn: RAG 管线函数，返回 {"answer", "is_refused", "contexts"(可选)}
        output_file: 可选，将 summary 作为首行、逐条结果作为后续行写入 JSONL
        judge_fn: 可选，LLM-as-judge 质量评分函数，签名为
                  (question, answer, contexts) -> {"faithfulness": float, "relevance": float}
    """
    results: list[dict] = []

    with open(eval_file, encoding="utf-8") as f:
        questions = [EvalQuestion.model_validate_json(line) for line in f if line.strip()]

    for q in tqdm(questions, desc="Evaluating E2E"):
        start = time.time()
        result = rag_fn(q.question)
        latency_ms = (time.time() - start) * 1000

        is_refused = bool(result.get("is_refused", False))
        if q.type == "unanswerable":
            is_correct = is_refused
        else:
            is_correct = not is_refused

        faithfulness = 0.0
        relevance = 0.0
        if judge_fn and q.type == "answerable" and not is_refused:
            contexts = result.get("contexts", [])
            scores = judge_fn(q.question, result.get("answer", ""), contexts)
            faithfulness = scores.get("faithfulness", 0.0)
            relevance = scores.get("relevance", 0.0)

        results.append(
            {
                "question_id": q.id,
                "question": q.question,
                "type": q.type,
                "answer": result.get("answer", ""),
                "is_refused": is_refused,
                "is_correct": is_correct,
                "latency_ms": latency_ms,
                "faithfulness": faithfulness,
                "relevance": relevance,
            }
        )

    n = len(results)
    answerable = [r for r in results if r["type"] == "answerable"]
    unanswerable = [r for r in results if r["type"] == "unanswerable"]

    summary = {
        "num_questions": n,
        "acceptance_rate": sum(r["is_correct"] for r in results) / n if n else 0,
        "refusal_rate": sum(r["is_refused"] for r in results) / n if n else 0,
        "answerable_acceptance": sum(r["is_correct"] for r in answerable) / len(answerable)
        if answerable
        else 0,
        "unanswerable_refusal_rate": sum(r["is_correct"] for r in unanswerable)
        / len(unanswerable)
        if unanswerable
        else 0,
        "avg_latency_ms": sum(r["latency_ms"] for r in results) / n if n else 0,
    }

    answered = [r for r in answerable if not r["is_refused"]]
    summary["avg_faithfulness"] = (
        sum(r["faithfulness"] for r in answered) / len(answered) if answered else 0
    )
    summary["avg_relevance"] = (
        sum(r["relevance"] for r in answered) / len(answered) if answered else 0
    )

    if output_file:
        output_file.parent.mkdir(parents=True, exist_ok=True)
        with open(output_file, "w", encoding="utf-8") as f:
            f.write(json.dumps(summary, ensure_ascii=False) + "\n")
            for r in results:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")

    return summary
