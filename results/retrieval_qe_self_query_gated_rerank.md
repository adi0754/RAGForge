# Retrieval Evaluation: `qe_self_query_gated_rerank.yaml`

| Metric | Value |
|---|---:|
| num_questions | 40 |
| avg_recall_at_1 | 0.8875 |
| avg_recall_at_5 | 1.0000 |
| avg_recall_at_10 | 1.0000 |
| avg_mrr | 0.9688 |
| avg_latency_ms | 956.3 |
| fallback_rate | 0.0000 |

## Per-Category Breakdown

| Category | N | R@1 | R@5 | R@10 | MRR | Latency(ms) | fallback_rate |
|---|---:|---:|---:|---:|---:|---:|---:|
| 上下文+关键词 | 7 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 610.1 | 0.0000 |
| 多文档关联 | 5 | 0.5000 | 1.0000 | 1.0000 | 1.0000 | 569.0 | 0.0000 |
| 简单直接 | 7 | 0.7143 | 1.0000 | 1.0000 | 0.8214 | 2685.8 | 0.0000 |
| 精确关键词 | 8 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 587.2 | 0.0000 |
| 跨层级上下文 | 8 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 597.4 | 0.0000 |
| 长尾组件 | 5 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 572.0 | 0.0000 |

- details: `results\retrieval_qe_self_query_gated_rerank.jsonl`
