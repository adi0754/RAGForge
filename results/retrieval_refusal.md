# Retrieval Evaluation: `refusal.yaml`

| Metric | Value |
|---|---:|
| num_questions | 40 |
| avg_recall_at_5 | 0.9625 |
| avg_recall_at_10 | 0.9875 |
| avg_mrr | 0.7827 |
| avg_latency_ms | 1818.6 |

## Per-Category Breakdown

| Category | N | R@5 | R@10 | MRR | Latency(ms) |
|---|---:|---:|---:|---:|---:|
| 上下文+关键词 | 7 | 0.8571 | 1.0000 | 0.8776 | 1771.6 |
| 多文档关联 | 5 | 0.9000 | 0.9000 | 0.9000 | 1799.3 |
| 简单直接 | 7 | 1.0000 | 1.0000 | 0.4881 | 1835.2 |
| 精确关键词 | 8 | 1.0000 | 1.0000 | 0.7708 | 1803.1 |
| 跨层级上下文 | 8 | 1.0000 | 1.0000 | 0.9167 | 1858.8 |
| 长尾组件 | 5 | 1.0000 | 1.0000 | 0.7500 | 1841.0 |

- details: `results\retrieval_refusal.jsonl`
