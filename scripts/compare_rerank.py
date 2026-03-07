"""对比 hybrid_rrf vs rerank 的逐题指标差异。

输出：
1. 逐题对比表（含 top-5 doc_id 变化）
2. 退化 case 详情（含 relevant_doc_ids 和排名变化）
3. 改善 case 详情
4. 分类维度汇总
"""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path


def load_results(path: Path) -> dict[str, dict]:
    """加载 JSONL 评测结果并按 question_id 建索引。"""
    data: dict[str, dict] = {}
    with path.open(encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            record = json.loads(line)
            data[record["question_id"]] = record
    return data


def load_eval_dataset(path: Path) -> dict[str, dict]:
    """加载评测数据集，获取 category 和 relevant_doc_ids。"""
    data: dict[str, dict] = {}
    with path.open(encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            record = json.loads(line)
            data[record["id"]] = record
    return data


def sort_question_ids(qids: list[str]) -> list[str]:
    """按 q1, q2, ... 的自然顺序排序。"""

    def _key(qid: str) -> tuple[int, str]:
        if qid.startswith("q") and qid[1:].isdigit():
            return (int(qid[1:]), qid)
        return (10**9, qid)

    return sorted(qids, key=_key)


def find_rank(doc_id: str, retrieved: list[str]) -> int | None:
    """找到 doc_id 在 retrieved 列表中的排名（1-based），未找到返回 None。"""
    for i, rid in enumerate(retrieved, start=1):
        if rid == doc_id:
            return i
    return None


def main() -> None:
    """打印逐题对比、退化/改善 case、分类汇总。"""
    hybrid = load_results(Path("results/retrieval_hybrid_rrf.jsonl"))
    rerank = load_results(Path("results/retrieval_rerank.jsonl"))
    eval_ds = load_eval_dataset(Path("eval/antdv_eval.jsonl"))

    # === 逐题对比表 ===
    headers = (
        f"{'QID':<6} {'Cat':<10} {'H_R@5':>5} {'R_R@5':>5} {'dR@5':>5} "
        f"{'H_MRR':>7} {'R_MRR':>7} {'dMRR':>7} "
        f"{'H_top5':<50} {'R_top5':<50}"
    )
    print(headers)
    print("-" * len(headers))

    degraded: list[dict] = []
    improved: list[dict] = []

    for qid in sort_question_ids(list(hybrid.keys())):
        h = hybrid[qid]
        r = rerank.get(qid)
        if r is None:
            continue

        dr5 = r["recall_at_5"] - h["recall_at_5"]
        dmrr = r["mrr"] - h["mrr"]
        h_docs = h.get("retrieved_doc_ids", [])[:5]
        r_docs = r.get("retrieved_doc_ids", [])[:5]
        category = eval_ds.get(qid, {}).get("category", "?")
        relevant = eval_ds.get(qid, {}).get("relevant_doc_ids", [])

        print(
            f"{qid:<6} {category:<10} {h['recall_at_5']:>5.2f} {r['recall_at_5']:>5.2f} {dr5:>+5.2f} "
            f"{h['mrr']:>7.4f} {r['mrr']:>7.4f} {dmrr:>+7.4f} "
            f"{str(h_docs):<50} {str(r_docs):<50}"
        )

        case_info = {
            "qid": qid,
            "question": h["question"],
            "category": category,
            "relevant": relevant,
            "dr5": dr5,
            "dmrr": dmrr,
            "h_mrr": h["mrr"],
            "r_mrr": r["mrr"],
            "h_r5": h["recall_at_5"],
            "r_r5": r["recall_at_5"],
            "h_docs": h.get("retrieved_doc_ids", [])[:10],
            "r_docs": r.get("retrieved_doc_ids", [])[:10],
        }

        if dr5 < 0 or dmrr < 0:
            degraded.append(case_info)
        elif dmrr > 0:
            improved.append(case_info)

    # === 退化 case 详情 ===
    print(f"\n{'='*80}")
    print(f"退化 case 共 {len(degraded)} 个")
    print(f"{'='*80}")
    for item in degraded:
        print(f"\n{item['qid']} [{item['category']}]: {item['question']}")
        print(f"  relevant_doc_ids: {item['relevant']}")
        print(f"  Recall@5: {item['h_r5']:.2f} → {item['r_r5']:.2f} ({item['dr5']:+.2f})")
        print(f"  MRR:      {item['h_mrr']:.4f} → {item['r_mrr']:.4f} ({item['dmrr']:+.4f})")
        for rel_id in item["relevant"]:
            h_rank = find_rank(rel_id, item["h_docs"])
            r_rank = find_rank(rel_id, item["r_docs"])
            h_str = f"rank {h_rank}" if h_rank else "not in top10"
            r_str = f"rank {r_rank}" if r_rank else "not in top10"
            print(f"  {rel_id}: {h_str} → {r_str}")
        print(f"  hybrid top5:  {item['h_docs'][:5]}")
        print(f"  rerank top5:  {item['r_docs'][:5]}")
        if len(item["r_docs"]) > 5:
            print(f"  rerank 6-10:  {item['r_docs'][5:]}")

    # === 改善 case 详情 ===
    print(f"\n{'='*80}")
    print(f"改善 case 共 {len(improved)} 个")
    print(f"{'='*80}")
    for item in improved:
        print(f"\n{item['qid']} [{item['category']}]: {item['question']}")
        print(f"  relevant_doc_ids: {item['relevant']}")
        print(f"  MRR: {item['h_mrr']:.4f} → {item['r_mrr']:.4f} ({item['dmrr']:+.4f})")
        for rel_id in item["relevant"]:
            h_rank = find_rank(rel_id, item["h_docs"])
            r_rank = find_rank(rel_id, item["r_docs"])
            h_str = f"rank {h_rank}" if h_rank else "not in top10"
            r_str = f"rank {r_rank}" if r_rank else "not in top10"
            print(f"  {rel_id}: {h_str} → {r_str}")
        print(f"  hybrid top5: {item['h_docs'][:5]}")
        print(f"  rerank top5: {item['r_docs'][:5]}")

    # === 分类维度汇总 ===
    print(f"\n{'='*80}")
    print("分类维度 MRR/Recall@5 对比")
    print(f"{'='*80}")
    cat_data: dict[str, list[dict]] = defaultdict(list)
    for qid in sort_question_ids(list(hybrid.keys())):
        r = rerank.get(qid)
        if r is None:
            continue
        category = eval_ds.get(qid, {}).get("category", "?")
        cat_data[category].append({
            "h_mrr": hybrid[qid]["mrr"],
            "r_mrr": r["mrr"],
            "h_r5": hybrid[qid]["recall_at_5"],
            "r_r5": r["recall_at_5"],
        })

    print(f"{'Category':<14} {'N':>3} {'H_MRR':>7} {'R_MRR':>7} {'ΔMRR':>7} {'H_R@5':>6} {'R_R@5':>6} {'ΔR@5':>6}")
    for cat in sorted(cat_data.keys()):
        items = cat_data[cat]
        n = len(items)
        h_mrr = sum(i["h_mrr"] for i in items) / n
        r_mrr = sum(i["r_mrr"] for i in items) / n
        h_r5 = sum(i["h_r5"] for i in items) / n
        r_r5 = sum(i["r_r5"] for i in items) / n
        print(
            f"{cat:<14} {n:>3} {h_mrr:>7.4f} {r_mrr:>7.4f} {r_mrr - h_mrr:>+7.4f} "
            f"{h_r5:>6.4f} {r_r5:>6.4f} {r_r5 - h_r5:>+6.4f}"
        )


if __name__ == "__main__":
    main()
