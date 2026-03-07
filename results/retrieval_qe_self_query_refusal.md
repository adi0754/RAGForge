# Retrieval Evaluation: `qe_self_query_refusal.yaml`

| Metric | Value |
|---|---:|
| num_questions | 40 |
| avg_recall_at_1 | 0.9125 |
| avg_recall_at_5 | 1.0000 |
| avg_recall_at_10 | 1.0000 |
| avg_mrr | 0.9875 |
| avg_latency_ms | 1120.8 |
| fallback_rate | 0.0000 |

## Per-Category Breakdown

| Category | N | R@1 | R@5 | R@10 | MRR | Latency(ms) | fallback_rate |
|---|---:|---:|---:|---:|---:|---:|---:|
| 上下文+关键词 | 7 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 892.4 | 0.0000 |
| 多文档关联 | 5 | 0.5000 | 1.0000 | 1.0000 | 1.0000 | 874.5 | 0.0000 |
| 简单直接 | 7 | 0.8571 | 1.0000 | 1.0000 | 0.9286 | 2651.7 | 0.0000 |
| 精确关键词 | 8 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 751.1 | 0.0000 |
| 跨层级上下文 | 8 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 619.1 | 0.0000 |
| 长尾组件 | 5 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 937.7 | 0.0000 |

- details: `results\retrieval_qe_self_query_refusal.jsonl`
