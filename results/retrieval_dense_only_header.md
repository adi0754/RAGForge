# Retrieval Evaluation: `dense_only_header.yaml`

| Metric | Value |
|---|---:|
| num_questions | 40 |
| avg_recall_at_1 | 0.6625 |
| avg_recall_at_5 | 0.9375 |
| avg_recall_at_10 | 0.9875 |
| avg_mrr | 0.8403 |
| avg_latency_ms | 764.1 |
| fallback_rate | 0.0000 |

## Per-Category Breakdown

| Category | N | R@1 | R@5 | R@10 | MRR | Latency(ms) | fallback_rate |
|---|---:|---:|---:|---:|---:|---:|---:|
| 上下文+关键词 | 7 | 0.7143 | 1.0000 | 1.0000 | 0.8571 | 877.7 | 0.0000 |
| 多文档关联 | 5 | 0.5000 | 0.9000 | 0.9000 | 1.0000 | 909.8 | 0.0000 |
| 简单直接 | 7 | 0.4286 | 0.8571 | 1.0000 | 0.6429 | 867.7 | 0.0000 |
| 精确关键词 | 8 | 0.6250 | 1.0000 | 1.0000 | 0.8125 | 616.2 | 0.0000 |
| 跨层级上下文 | 8 | 0.8750 | 0.8750 | 1.0000 | 0.8889 | 541.2 | 0.0000 |
| 长尾组件 | 5 | 0.8000 | 1.0000 | 1.0000 | 0.9000 | 907.4 | 0.0000 |

- details: `results\retrieval_dense_only_header.jsonl`
