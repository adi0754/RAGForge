# Retrieval Evaluation: `rerank.yaml`

| Metric | Value |
|---|---:|
| num_questions | 40 |
| avg_recall_at_5 | 0.9625 |
| avg_recall_at_10 | 0.9875 |
| avg_mrr | 0.7827 |
| avg_latency_ms | 1773.0 |

## Per-Category Breakdown

| Category | N | R@5 | R@10 | MRR | Latency(ms) |
|---|---:|---:|---:|---:|---:|
| 上下文+关键词 | 7 | 0.8571 | 1.0000 | 0.8776 | 1766.9 |
| 多文档关联 | 5 | 0.9000 | 0.9000 | 0.9000 | 1751.3 |
| 简单直接 | 7 | 1.0000 | 1.0000 | 0.4881 | 1751.1 |
| 精确关键词 | 8 | 1.0000 | 1.0000 | 0.7708 | 1801.8 |
| 跨层级上下文 | 8 | 1.0000 | 1.0000 | 0.9167 | 1795.3 |
| 长尾组件 | 5 | 1.0000 | 1.0000 | 0.7500 | 1751.8 |

- details: `results\retrieval_rerank.jsonl`
