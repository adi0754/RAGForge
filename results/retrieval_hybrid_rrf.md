# Retrieval Evaluation: `hybrid_rrf.yaml`

| Metric | Value |
|---|---:|
| num_questions | 40 |
| avg_recall_at_1 | 0.8125 |
| avg_recall_at_5 | 1.0000 |
| avg_recall_at_10 | 1.0000 |
| avg_mrr | 0.9313 |
| avg_latency_ms | 612.2 |
| fallback_rate | 0.0000 |

## Per-Category Breakdown

| Category | N | R@1 | R@5 | R@10 | MRR | Latency(ms) | fallback_rate |
|---|---:|---:|---:|---:|---:|---:|---:|
| 上下文+关键词 | 7 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 634.5 | 0.0000 |
| 多文档关联 | 5 | 0.5000 | 1.0000 | 1.0000 | 1.0000 | 588.4 | 0.0000 |
| 简单直接 | 7 | 0.5714 | 1.0000 | 1.0000 | 0.7500 | 567.3 | 0.0000 |
| 精确关键词 | 8 | 0.8750 | 1.0000 | 1.0000 | 0.9375 | 591.7 | 0.0000 |
| 跨层级上下文 | 8 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 609.9 | 0.0000 |
| 长尾组件 | 5 | 0.8000 | 1.0000 | 1.0000 | 0.9000 | 704.3 | 0.0000 |

- details: `results\retrieval_hybrid_rrf.jsonl`
