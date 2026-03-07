"""检索评测。

知识点总览：
- 本模块负责“离线评测检索质量”，不依赖 LLM，只评估检索阶段好坏。
- 典型流程：
    1. 读取标注好的评测集（每行一个问题及其相关文档 id）
    2. 调用你实现的 `retrieve_fn` 获取检索结果
    3. 计算 Recall@K、MRR 等指标并汇总
- 这种“离线指标评测”是迭代 RAG 系统的基础能力，方便你在不调用模型的情况下迅速比较方案。
"""

from __future__ import annotations

import time
from collections import defaultdict
from pathlib import Path
from typing import Callable

from tqdm import tqdm

from .dataset_schema import EvalQuestion, EvalResult
from .metrics import mean_reciprocal_rank, recall_at_k


def run_retrieval_eval(
    eval_file: Path,
    retrieve_fn: Callable[[str], list[dict]],
    output_file: Path | None = None,
    audit_getter: Callable[[], dict] | None = None,
) -> dict:
    """运行检索离线评测。

    Args:
        eval_file: 评测数据集文件，每行一个 JSON，格式见 `EvalQuestion`
        retrieve_fn: 实际的检索函数，签名为 `retrieve_fn(question: str) -> list[dict]`
        output_file: 可选，将逐条评测结果写入 JSONL 方便后续分析

    Returns:
        一个包含平均 Recall@K / MRR 等指标的 summary 字典

    关键知识点：
    - **解耦评测逻辑与检索实现**：通过 `retrieve_fn` 把两者分离，便于复用。
    - **只评 answerable 问题**：不可回答的问题不参与召回评测，避免干扰指标。
    """
    results: list[EvalResult] = []

    with open(eval_file, encoding="utf-8") as f:
        # 评测集采用 JSON Lines 格式，一行一个样本，便于流式读取和追加
        questions = [EvalQuestion.model_validate_json(line) for line in f if line.strip()]
    q_category = {q.id: q.category for q in questions if q.type == "answerable"}

    for q in tqdm(questions, desc="Evaluating retrieval"):
        # 只评估可回答（answerable）的问题，和“不可回答检测”任务解耦
        if q.type != "answerable":
            continue

        # retrieve_fn 是你在外部构造的检索函数，可以是 Dense/Sparse/Hybrid 任意组合
        t0 = time.perf_counter()
        retrieved = retrieve_fn(q.question)
        audit = audit_getter() if audit_getter else {}
        latency_ms = (time.perf_counter() - t0) * 1000
        # 只关心文档 id，用于和标注的 relevant_doc_ids 对比
        retrieved_ids = [r.get("doc_id", "") for r in retrieved]

        r1 = recall_at_k(q.relevant_doc_ids, retrieved_ids, k=1)
        r5 = recall_at_k(q.relevant_doc_ids, retrieved_ids, k=5)
        r10 = recall_at_k(q.relevant_doc_ids, retrieved_ids, k=10)
        mrr = mean_reciprocal_rank(q.relevant_doc_ids, retrieved_ids)

        results.append(
            EvalResult(
                question_id=q.id,
                question=q.question,
                retrieved_doc_ids=retrieved_ids[:10],
                recall_at_1=r1,
                recall_at_5=r5,
                recall_at_10=r10,
                mrr=mrr,
                latency_ms=latency_ms,
                qe_strategy=audit.get("strategy", ""),
                qe_queries=audit.get("queries", []),
                qe_component_filter=audit.get("component_filter", []),
                qe_used_fallback=audit.get("used_fallback", False),
                llm_model=audit.get("llm_model", ""),
                prompt_version=audit.get("prompt_version", ""),
            )
        )

    n = len(results)
    summary = {
        "num_questions": n,
        "avg_recall_at_1": sum(r.recall_at_1 for r in results) / n if n else 0,
        "avg_recall_at_5": sum(r.recall_at_5 for r in results) / n if n else 0,
        "avg_recall_at_10": sum(r.recall_at_10 for r in results) / n if n else 0,
        "avg_mrr": sum(r.mrr for r in results) / n if n else 0,
        "avg_latency_ms": sum(r.latency_ms for r in results) / n if n else 0,
        "fallback_rate": sum(1 for r in results if r.qe_used_fallback) / n if n else 0,
    }

    cat_results: dict[str, list[EvalResult]] = defaultdict(list)
    for r in results:
        cat = q_category.get(r.question_id) or "unknown"
        cat_results[cat].append(r)

    per_category = {}
    for cat, cat_rs in sorted(cat_results.items()):
        cn = len(cat_rs)
        per_category[cat] = {
            "num_questions": cn,
            "avg_recall_at_1": sum(r.recall_at_1 for r in cat_rs) / cn,
            "avg_recall_at_5": sum(r.recall_at_5 for r in cat_rs) / cn,
            "avg_recall_at_10": sum(r.recall_at_10 for r in cat_rs) / cn,
            "avg_mrr": sum(r.mrr for r in cat_rs) / cn,
            "avg_latency_ms": sum(r.latency_ms for r in cat_rs) / cn,
            "fallback_rate": sum(1 for r in cat_rs if r.qe_used_fallback) / cn,
        }
    summary["per_category"] = per_category

    if output_file:
        output_file.parent.mkdir(parents=True, exist_ok=True)
        with open(output_file, "w", encoding="utf-8") as f:
            for r in results:
                f.write(r.model_dump_json() + "\n")

    return summary
