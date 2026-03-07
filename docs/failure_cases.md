# 失败案例归因（大白话版）

这份文档只做一件事：把“哪里没找准、为什么没找准、下一步怎么改”说清楚。

数据来源（最新）：

检索评测详细结果见 `results/retrieval_*.md`。原始逐条数据（`.jsonl`）通过评测命令生成，未提交到仓库，可通过 `inv eval-retrieval --config configs/<name>.yaml` 重跑。

评测范围：`eval/antdv_eval.jsonl` 里的 40 条可回答问题。

## 先用人话看懂两个指标

- `Recall@5`：前 5 条检索结果里，是否把该找的文档找齐。`1.0` 就是找齐了。
- `MRR`：正确文档排得靠不靠前。越接近 `1.0` 越好。

## 一句话总结

- `hybrid_rrf` 最稳：40 题都能在前 5 找齐（`Recall@5=1.0000`）。
- `chunk_header` 这版有 3 题掉坑（`q6/q24/q31`）。
- `rerank/refusal/best` 都在同两题翻车（`q21/q35`），而且不少题“虽然找到了，但排位变差”。

---

## Case 1：`q6`（Cascader）在 `chunk_header` 里彻底跑偏

- 问题：`Cascader 组件的 loadData 如何实现异步加载选项？`
- 发生了什么：
  - `chunk_header` 的前 5 条里没有 `cascader-zh-CN`
  - 指标：`Recall@5=0.0000`，`MRR=0.1111`
- 为什么：关键词“异步/加载”太泛，被 `tabs/skeleton/spin` 这类文档抢了前排。
- 怎么改：这类问题优先用 `hybrid_rrf`。
- 为什么这么改：`hybrid_rrf` 同时看“语义相似”和“关键词匹配”，不容易被泛词带跑偏。
- 改完效果：`hybrid_rrf` 下 `Recall@5=1.0000`，`MRR=1.0000`。

## Case 2：`q24`（Button 类型）在 `chunk_header` 被“通用文档”压住

- 问题：`Button 组件有哪些类型？`
- 发生了什么：
  - `chunk_header` 前 5 条没有 `button-zh-CN`
  - 指标：`Recall@5=0.0000`，`MRR=0.1667`
- 为什么：问法“有哪些类型”很常见，系统更容易先给“概览类文档”。
- 怎么改：对“明确组件名”的问题加优先级（比如命中 `Button` 就优先 `button-zh-CN`）。
- 为什么这么改：用户已经点名组件了，系统就应该先保证把这个组件文档顶上来。
- 改完效果：`rerank` 下至少能回到 `Recall@5=1.0000`（`MRR=0.5000`）。

## Case 3：`q31`（Form + DatePicker）是典型“多文档问题”

- 问题：`如何在 Form 中使用 DatePicker 并设置日期校验规则？`
- 发生了什么：
  - `baseline/chunk_header` 基本只找到了 `date-picker-zh-CN`，漏了 `form-zh-CN`
  - 指标：`Recall@5=0.5000`（只命中一半）
- 为什么：这是“要两个文档一起看”的问题，但 dense 检索更容易只盯住一个主词。
- 怎么改：多文档问题优先 `hybrid_rrf`，并加“至少覆盖 2 个文档族”的约束。
- 为什么这么改：这类题本来就要两份资料，规则里明确“至少两类文档”才能避免只答一半。
- 改完效果：`hybrid_rrf` 下恢复到 `Recall@5=1.0000`。

## Case 4：`q21`（Transfer）在 rerank 系列配置里硬翻车

- 问题：`Transfer 的 targetKeys 和 onChange 如何实现受控穿梭？`
- 发生了什么：
  - `rerank/refusal/best` 前 5 条全是 `upload/table/affix/tree...`
  - `transfer-zh-CN` 被挤到后面
  - 指标：`Recall@5=0.0000`，`Recall@10=1.0000`，`MRR≈0.14~0.17`
- 为什么：rerank 把“泛 API 词”看得更重，把组件名信号压下去了。
- 怎么改：问题里出现明确组件名时，关闭 rerank 或降低 rerank 权重。
- 为什么这么改：组件名是最强信号，先保住它，再谈语义重排，能直接减少这种硬翻车。
- 改完效果：`hybrid_rrf` 下 `Recall@5=1.0000`，`MRR=1.0000`。

## Case 5：`q35`（ConfigProvider + Empty）在 rerank 系列丢了“第二文档”

- 问题：`ConfigProvider 如何全局配置 Empty 组件的空状态描述？`
- 发生了什么：
  - `rerank/refusal/best` 只抓住了 `config-provider-zh-CN`，没把 `empty-zh-CN` 抓进前 5
  - 指标：`Recall@5=0.5000`
- 为什么：rerank 偏向“一个主文档”，对“两个文档都要”的题不友好。
- 怎么改：多文档题目加覆盖规则，不允许只保留单文档视角。
- 为什么这么改：只命中一个文档就会漏关键信息，覆盖规则能强制把“第二份答案”带回来。
- 改完效果：`baseline/chunk_header/hybrid_rrf` 都是 `Recall@5=1.0000`。

## Case 6：`q9`（DatePicker）不是没找到，是被排后了

- 问题：`DatePicker 的 disabledDate 属性怎么用？`
- 发生了什么：
  - `hybrid_rrf`：`MRR=1.0000`（排位很靠前）
  - `rerank/refusal/best`：`MRR=0.3333`（从第 1 位掉到第 3 位）
- 为什么：`calendar/time-picker` 跟 `date-picker` 太像，rerank 改排后把目标文档后移。
- 怎么改：组件名精确命中时，至少保住前 2 位。
- 为什么这么改：把目标组件钉在前排，可以显著减少“找到了但排太后”的问题。
- 改完效果：切回 `hybrid_rrf` 可恢复首位命中。

## Case 7：`q14`（TreeSelect）被“近亲组件 Tree”抢位

- 问题：`TreeSelect 的 treeCheckable 属性如何开启复选框模式？`
- 发生了什么：
  - `rerank/refusal/best`：`MRR=0.3333`
  - `hybrid_rrf/chunk_header`：`MRR=1.0000`
- 为什么：`Tree` 和 `TreeSelect` 语义太近，rerank 更容易选错“近亲”。
- 怎么改：明确写了组件名时，组件名优先级要高于语义近似。
- 为什么这么改：先区分“同家族但不同组件”，能避免模型把近似词当成同一个东西。
- 改完效果：`hybrid_rrf` 稳定恢复到前排。

## Case 8：`q39`（FloatButton）被 CHANGELOG 抢到前面

- 问题：`FloatButton 悬浮按钮如何设置回到顶部功能？`
- 发生了什么：
  - `rerank/refusal/best`：`MRR=0.2500`
  - 前几位被 `CHANGELOG/migration-v4/notification` 占掉
- 为什么：rerank 对“变更日志、迁移文档”给了过高分。
- 怎么改：普通组件问答里，下调 `CHANGELOG/migration` 权重。
- 为什么这么改：用户问的是“怎么用组件”，不是“版本变更历史”，权重应该跟问题意图一致。
- 改完效果：`hybrid_rrf` 下 `float-button-zh-CN` 回到第 1 位。

---

## 落地建议（按优先级）

1. ~~默认用 `hybrid_rrf` 当线上检索基线。~~ → 已升级为 `qe_self_query`，在 hybrid_rrf 基础上加组件名自动提取 + 硬过滤，Recall@1 从 0.81 升到 0.91。
2. ~~rerank 改成”有条件开关”~~ → 已实验验证 `gated_rerank`，结论是不值得：即使门控也会把通用文档题排坏（见 QE Case G）。
3. `CHANGELOG/migration` 只在”升级迁移类问题”里提权，普通组件问答降权。（尚未实施）
4. ~~多文档问题加覆盖约束，避免只命中一个文档。~~ → 已实现 OR 过滤 + min_coverage 约束（见 QE Case C）。
5. 下一步优先重做 refusal 信号设计（当前 retrieval-score refusal 对 QE 链路不敏感）。

---

## QE Phase B 补充（2026-03-07）

这轮新增了 `qe_expansion / qe_self_query / qe_hyde` 三条实验轨道。结论先说在前面：

- `qe_self_query` 是当前最优解，`Recall@1=0.9125`，`MRR=0.9875`，`fallback_rate=0.0000`。
- `qe_expansion` 也有效，但新 provider 下平均每题仍要 `7.7s`，默认链路还是不划算。
- `qe_hyde` 对 dense-only 有明显增益，但平均每题 `38.6s`，而且它不是单变量实验。

### QE Case A：`q24`（Button 类型）被 self_query 直接修掉

- 问题：`Button 组件有哪些类型？`
- `hybrid_rrf`：`button-zh-CN` 只排到第 4，`R@1=0.0`，`MRR=0.25`
- `qe_self_query`：命中 `component_filter=["button"]`，结果只保留 `button-zh-CN`，`R@1=1.0`，`MRR=1.0`
- 结论：明确点名组件时，self_query 比 expansion 更直接，也比 rerank 更稳。

### QE Case B：`q16`（InputNumber stringMode）同样吃到了明确组件名收益

- 问题：`InputNumber 的 stringMode 属性在什么场景下使用？`
- `hybrid_rrf`：第 1 条是 `app-zh-CN`，目标文档退到第 2，`R@1=0.0`
- `qe_self_query`：抽到 `input-number` 后直接回到首位，`R@1=1.0`，`MRR=1.0`
- 结论：self_query 对“组件名 + 属性”类问题非常稳定。

### QE Case C：`q31` / `q35` 的多文档题没有被 OR 过滤误伤

- `q31`：`Form + DatePicker`
  `qe_self_query` 的 `component_filter=["form","date-picker"]`，结果保留两篇文档，`R@5` 仍是 `1.0`
- `q35`：`ConfigProvider + Empty`
  `qe_self_query` 的 `component_filter=["config-provider","empty"]`，结果仍覆盖两篇文档，`R@5` 仍是 `1.0`
- 结论：这次 OR 过滤没有把多文档题压成单文档题，覆盖约束是生效的。

### QE Case D：`q21` / `q14` 这类旧失败点在 self_query 下没有新回归

- `q21` Transfer：`qe_self_query` 直接只返回 `transfer-zh-CN`
- `q14` TreeSelect：`qe_self_query` 直接只返回 `tree-select-zh-CN`
- 结论：self_query 不只是“能修”，还把组件近邻干扰基本清掉了。

### QE Case E：HyDE 能救 dense-only 的口语化题，但会伤多文档题

- `q6` Cascader 异步加载：
  dense-only 基线 `R@5=0.0`，`qe_hyde` 提升到 `R@1=1.0 / R@5=1.0`
- `q24` Button 类型：
  dense-only 基线 `R@5=0.0`，`qe_hyde` 也能抬到 `R@1=1.0`
- `q35` ConfigProvider + Empty：
  dense-only 基线 `R@5=1.0`，`qe_hyde` 反而掉到 `R@5=0.5`
- 结论：HyDE 适合补 dense 的语义召回，但对多文档覆盖不稳定，不能直接替代 hybrid 主线。

---

## QE Phase C 补充（2026-03-07）

Phase C 的两个组合分支都已经验证完了，结论都是否定的：

- `qe_self_query_refusal`：检索层没有回归，但 `acceptance_rate` 仍是 `0.7273`，`refusal_rate=0.0000`，说明当前 refusal 配置根本没触发。
- `qe_self_query_gated_rerank`：检索层回退到 `Recall@1=0.8875 / MRR=0.9688`，而且 e2e 也没有比 `qe_self_query` 更好。

### QE Case F：`qe_self_query_refusal` 没问题，但也没收益

- `qe_self_query`：`acceptance_rate=0.7273`，`refusal_rate=0.0000`
- `qe_self_query_refusal`：`acceptance_rate=0.7273`，`refusal_rate=0.0000`
- 结论：这不是检索问题，而是当前 retrieval-score refusal 信号对这条链路不敏感，阈值没有把“应该拒答”的题筛出来。

### QE Case G：`gated_rerank` 把 `q25/q27` 这类通用题排坏了

- `q25` 安装问题：
  `qe_self_query` 里 `getting-started-zh-CN` 排第 2，`MRR=0.5`；
  `qe_self_query_gated_rerank` 里掉到第 4，`MRR=0.25`
- `q27` 国际化问题：
  `qe_self_query` 里 `i18n-zh-CN` 在第 1，`R@1=1.0 / MRR=1.0`；
  `qe_self_query_gated_rerank` 里掉到第 2，`R@1=0.0 / MRR=0.5`
- 结论：就算门控只在“没有 component_filter”的题上触发，rerank 还是会把这类通用入口文档排坏，所以这条分支不值得保留。

## 当前收口建议

- 默认链路收在 `qe_self_query`
- 不叠加当前版本的 `refusal`
- 不叠加 `gated_rerank`
- 如果还要继续优化，优先重做 refusal signal，而不是继续增加组合配置
