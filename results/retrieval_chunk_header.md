# Retrieval Evaluation: `chunk_header.yaml`

| Metric | Value |
|---|---:|
| num_questions | 40 |
| avg_recall_at_5 | 0.9375 |
| avg_recall_at_10 | 0.9875 |
| avg_mrr | 0.8403 |
| avg_latency_ms | 559.6 |

## Per-Category Breakdown

| Category | N | R@5 | R@10 | MRR | Latency(ms) |
|---|---:|---:|---:|---:|---:|
| 上下文+关键词 | 7 | 1.0000 | 1.0000 | 0.8571 | 563.8 |
| 多文档关联 | 5 | 0.9000 | 0.9000 | 1.0000 | 572.2 |
| 简单直接 | 7 | 0.8571 | 1.0000 | 0.6429 | 559.1 |
| 精确关键词 | 8 | 1.0000 | 1.0000 | 0.8125 | 557.5 |
| 跨层级上下文 | 8 | 0.8750 | 1.0000 | 0.8889 | 565.2 |
| 长尾组件 | 5 | 1.0000 | 1.0000 | 0.9000 | 536.2 |

- details: `results\retrieval_chunk_header.jsonl`
