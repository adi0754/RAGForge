# Retrieval Evaluation: `baseline.yaml`

| Metric | Value |
|---|---:|
| num_questions | 40 |
| avg_recall_at_5 | 0.9875 |
| avg_recall_at_10 | 0.9875 |
| avg_mrr | 0.9125 |
| avg_latency_ms | 524.1 |

## Per-Category Breakdown

| Category | N | R@5 | R@10 | MRR | Latency(ms) |
|---|---:|---:|---:|---:|---:|
| 上下文+关键词 | 7 | 1.0000 | 1.0000 | 0.9286 | 513.7 |
| 多文档关联 | 5 | 0.9000 | 0.9000 | 1.0000 | 519.2 |
| 简单直接 | 7 | 1.0000 | 1.0000 | 0.9286 | 536.4 |
| 精确关键词 | 8 | 1.0000 | 1.0000 | 0.7500 | 518.0 |
| 跨层级上下文 | 8 | 1.0000 | 1.0000 | 0.9375 | 541.4 |
| 长尾组件 | 5 | 1.0000 | 1.0000 | 1.0000 | 508.2 |

- details: `results\retrieval_baseline.jsonl`
