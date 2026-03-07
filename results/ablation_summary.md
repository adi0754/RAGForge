# Ablation Summary

> **当前推荐配置：`configs/qe_self_query.yaml`**（Recall@1=0.9125, MRR=0.9875, avg_latency=1158.7ms）

## 检索指标（基础消融）

| Config       | Chunking | Retrieval | Rerank | Recall@5 | MRR    |
| ------------ | -------- | --------- | ------ | -------- | ------ |
| baseline     | fixed    | dense     | ❌     | 0.9875   | 0.9125 |
| chunk_header | header   | dense     | ❌     | 0.9375   | 0.8403 |
| hybrid_rrf   | header   | hybrid    | ❌     | 1.0000   | 0.9313 |
| rerank       | header   | hybrid    | ✅     | 0.9625   | 0.7827 |
| refusal      | header   | hybrid    | ✅     | 0.9625   | 0.7827 |
| best         | header   | hybrid    | ✅     | 0.9625   | 0.7833 |

## E2E 指标

| Config   | Refusal   | Acceptance Rate | Refusal Rate | False Answer | Avg Latency |
| -------- | --------- | --------------- | ------------ | ------------ | ----------- |
| baseline | ❌        | 72.73%          | 0.00%        | 100.00%      | 18071.4 ms  |
| refusal  | threshold | 67.27%          | 27.27%       | 60.00%       | 11259.3 ms  |
| best     | margin    | 63.64%          | 41.82%       | 40.00%       | 9470.5 ms   |

> False Answer 定义：`unanswerable` 问题中未拒答的比例（`1 - unanswerable_refusal_rate`）。

## 大白话解读

- 先看”找资料能力”，`hybrid_rrf` 最强，Recall@5 和 MRR 都是最高。
- `qe_self_query` 在 `hybrid_rrf` 基础上进一步提升精准度：Recall@1 从 0.81 升到 0.91，MRR 从 0.93 升到 0.99，代价是每题多约 0.5s（LLM 组件名提取），是当前推荐配置。
- `qe_expansion` 和 `qe_self_query` 指标一样，但每题要多花 7s，性价比不高。
- `rerank` 这次没有带来收益，反而把检索结果拉差了，而且会更慢。
- `baseline` 不会拒答，能答的都答，但遇到答不出来的问题也硬答，所以 `False Answer = 100%`。
- `refusal`（threshold）开始学会”不会就说不会”，幻觉下降到 60%，但会少答一些本来能答的问题。
- `best`（margin）更保守，幻觉继续降到 40%，代价是拒答更多，整体通过率再降一点。

> 口径说明：这里的 `Acceptance Rate` 不是“答案内容完全正确率”，而是“可回答问题不拒答 + 不可回答问题正确拒答”的综合结果。

## 各配置 Trade-off（怎么选）

| Config | 优点 | 缺点 | 适用场景 |
| ------ | ---- | ---- | -------- |
| baseline | 覆盖高，不拒答，流程简单 | 幻觉最高（会乱答） | 内部演示、先打通链路 |
| chunk_header | 思路上更结构化切分 | 本次实测指标不如 baseline | 暂不推荐作为默认 |
| hybrid_rrf | 检索效果最好，资料找得最准 | 还没解决”不会就别乱答” | 做检索基线、后续叠加策略 |
| **qe_self_query** | **在 hybrid_rrf 上再提 Recall@1 +0.10、MRR +0.06，latency 仅增 0.5s** | **refusal 尚未适配** | **当前推荐默认配置** |
| qe_expansion | 指标与 qe_self_query 持平 | 每题约 7.7s，性价比不高 | 验证多查询融合思路 |
| qe_hyde | 能显著拉升 dense 检索效果 | 每题约 38.6s，双变量实验 | 验证 HyDE 思路 |
| rerank | 理论上可优化排序 | 本次实测排序变差、耗时增加 | 需要继续调参后再用 |
| refusal | 幻觉明显下降，通过率和安全性较平衡 | 仍有 60% unanswerable 会误答 | 想要”稳一点”但不想太保守 |
| best | 幻觉最低，平均延迟也最低 | 拒答偏多，答得更保守 | 线上优先安全、宁可少答 |

## 数据来源

### 检索评测结果（已提交，可直接查看）

- `results/retrieval_baseline.md`
- `results/retrieval_chunk_header.md`
- `results/retrieval_hybrid_rrf.md`
- `results/retrieval_qe_expansion.md`
- `results/retrieval_qe_self_query.md`
- `results/retrieval_dense_only_header.md`
- `results/retrieval_qe_hyde.md`
- `results/retrieval_qe_self_query_refusal.md`
- `results/retrieval_qe_self_query_gated_rerank.md`
- `results/retrieval_rerank.md`
- `results/retrieval_refusal.md`
- `results/retrieval_best.md`

### E2E 评测结果（需本地重跑生成）

E2E 原始结果（`.jsonl`）未提交到仓库。可通过以下命令重跑：

```bash
inv eval-e2e --config configs/baseline.yaml
inv eval-e2e --config configs/refusal.yaml
inv eval-e2e --config configs/best.yaml
```

> 本表中的 E2E 数据（Acceptance Rate / Refusal Rate / False Answer / Avg Latency）来自本地实验运行结果。

---

## QE Phase B（2026-03-06）

### 单因素结论表

> 口径：只比较 `hybrid_rrf / qe_expansion / qe_self_query`，其余配置保持 `hybrid_rrf` 一致。
> `Recall@5` 已经饱和到 `1.0000`，QE 主要看 `Recall@1 / MRR / avg_latency_ms / fallback_rate`。
> 2026-03-07 已用新 LLM provider 重跑 `qe_expansion / qe_self_query`；`qe_hyde` 仍沿用 2026-03-06 的结果，因为它不影响 Phase C 的策略选择。

| Config | Recall@1 | MRR | fallback_rate | Avg Latency | 备注 |
| ------ | -------- | --- | ------------- | ----------- | ---- |
| hybrid_rrf | 0.8125 | 0.9313 | 0.0000 | 612.2 ms | 原始对照组 |
| qe_expansion | 0.9125 | 0.9875 | 0.0000 | 7704.9 ms | 新 provider 下明显提速，但仍比 self_query 慢很多 |
| qe_self_query | 0.9125 | 0.9875 | 0.0000 | 1158.7 ms | 新 provider 下仍是默认首选 |

### HyDE 旁路实验

> 口径：`qe_hyde` 同时改变了 QE 策略和检索模式，只和 dense-only 基线对比，不进入单因素结论表。

| Config | Recall@1 | MRR | fallback_rate | Avg Latency | 备注 |
| ------ | -------- | --- | ------------- | ----------- | ---- |
| dense_only_header | 0.6625 | 0.8403 | 0.0000 | 764.1 ms | dense-only 对照组 |
| qe_hyde | 0.8375 | 0.9500 | 0.0000 | 38571.5 ms | 能显著拉升 dense 指标，但每题约 38.6s |

### Phase B 结论

- `qe_self_query` 仍是当前最合理的 Phase C 稳定层：`Recall@1 +0.1000`、`MRR +0.0562`，latency 约 `1.16s/题`，而且 `fallback_rate=0.0000`。
- `qe_expansion` 在新 provider 下也达到和 `qe_self_query` 相同的检索指标，但延迟仍约是 `6.6x`，默认值不选它。
- `qe_hyde` 证明“HyDE + dense”有效，但它是双变量实验，且延迟过高，暂时不进入默认路线。
- 新 provider 对 self-query 的兼容问题已经修正：当模型用 `None` 表示“无组件”时，按空字符串处理，不再误记为 fallback。

### 关键样例

| Question | hybrid_rrf | qe_self_query | 说明 |
| -------- | ---------- | ------------- | ---- |
| `q24` Button 类型 | `R@1=0.0 / MRR=0.25` | `R@1=1.0 / MRR=1.0` | `button` 硬过滤直接把组件文档顶到首位 |
| `q16` InputNumber stringMode | `R@1=0.0 / MRR=0.5` | `R@1=1.0 / MRR=1.0` | 明确组件名题收益稳定 |
| `q21` Transfer 受控穿梭 | `R@1=1.0 / MRR=1.0` | `R@1=1.0 / MRR=1.0` | Self-query 保住了原本正确结果，没有回归 |
| `q31` Form + DatePicker | `R@1=0.5 / R@5=1.0` | `R@1=0.5 / R@5=1.0` | OR 过滤保留了 `form + date-picker` 双文档 |
| `q35` ConfigProvider + Empty | `R@1=0.5 / R@5=1.0` | `R@1=0.5 / R@5=1.0` | OR 过滤保留了 `config-provider + empty` 双文档 |
| `q6` Cascader 异步加载（HyDE 轨道） | dense-only: `R@1=0.0 / R@5=0.0` | hyde: `R@1=1.0 / R@5=1.0` | HyDE 对口语化 / 描述性问法有效 |

---

## QE Phase C（2026-03-07）

### 检索层确认

| Config | Recall@1 | MRR | fallback_rate | Avg Latency | 备注 |
| ------ | -------- | --- | ------------- | ----------- | ---- |
| qe_self_query | 0.9125 | 0.9875 | 0.0000 | 1158.7 ms | Phase C 稳定层基线 |
| qe_self_query_refusal | 0.9125 | 0.9875 | 0.0000 | 1120.8 ms | +refusal 后检索层无回归 |
| qe_self_query_gated_rerank | 0.8875 | 0.9688 | 0.0000 | 956.3 ms | 可选分支，检索指标回退 |
| best（当前 provider） | 0.6000 | 0.7833 | 0.0000 | 1462.1 ms | 全量 rerank + refusal，对照组 |

### E2E 对比

| Config | acceptance_rate | refusal_rate | answerable_acceptance | unanswerable_refusal_rate | Avg Latency | 备注 |
| ------ | --------------- | ------------ | --------------------- | ------------------------- | ----------- | ---- |
| qe_self_query | 0.7273 | 0.0000 | 1.0000 | 0.0000 | 7597.7 ms | 无 refusal |
| qe_self_query_refusal | 0.7273 | 0.0000 | 1.0000 | 0.0000 | 8021.5 ms | 当前 refusal 配置没有触发 |
| qe_self_query_gated_rerank | 0.7273 | 0.0000 | 1.0000 | 0.0000 | 8062.0 ms | gated_rerank 没带来 e2e 收益 |
| best（当前 provider） | 0.6364 | 0.4182 | 0.6500 | 0.6000 | 5200.9 ms | 保守但答题损失明显 |

### Phase C 结论

- 可以进入 Phase C，但当前有效结论只有”`qe_self_query` 稳定层成立”。
- `qe_self_query_refusal` 这一轮没有带来净收益：检索层无回归，但 e2e 指标和 baseline 完全一致，而且更慢。
- `qe_self_query_gated_rerank` 也不值得收：它只在“无 component_filter”的题上触发，但仍把 `q25/q27` 这类通用文档题排坏了，`Recall@1` 从 `0.9125` 掉到 `0.8875`。
- 原因不是新 provider 不稳定；问题在于现有 retrieval-score refusal 口径对这条链路不敏感，当前阈值配置没有触发拒答。
- 到这里，这份计划的“可选 gated_rerank 分支”也已经验证完毕，结论是否定的：最终推荐仍然是 `qe_self_query`，不叠加 `refusal` 或 `gated_rerank`。
- 后续如果还要继续迭代，已经超出原计划范围，优先应该重做 refusal 信号设计，而不是继续扩展 Phase C 配置矩阵。
