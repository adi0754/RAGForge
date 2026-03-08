<div align="center">

# RAGForge

### 可复现的 RAG 调优实验模板

从数据处理到评测的完整 Pipeline，包含 12 组消融实验、完整评测框架和失败案例归因<br>
不依赖 LangChain / LlamaIndex，每个环节手写实现、独立可控

[English](README_en.md) | 中文文档

---

[![CI](https://github.com/adi0754/RAGForge/actions/workflows/ci.yml/badge.svg)](https://github.com/adi0754/RAGForge/actions)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.11+-3776AB.svg)](https://python.org)
[![FAISS](https://img.shields.io/badge/FAISS-Vector%20Search-blue)](https://github.com/facebookresearch/faiss)
[![OpenAI Compatible](https://img.shields.io/badge/LLM-OpenAI%20Compatible-412991)](https://openai.com)

</div>

---

## 项目背景

> RAG（检索增强生成）是 LLM 应用最常见的落地架构，但大多数 RAG 项目停留在"跑通 demo"阶段 —
> 缺少系统化的评测、消融实验和失败归因。RAGForge 提供一个完整的调优实验模板：
> 从数据处理到评测闭环，每个环节独立可控，每次调优都有数据支撑、可量化、可复现。

| 大多数 RAG 项目 | RAGForge     |
| --------------- | ------------ |
| 跑通 demo       | 跑通 + 评测  |
| 凭感觉调参      | 有离线评测   |
| 输出 bot        | 输出实验矩阵 |
| 不知道优化哪里  | 知道每步收益 |

## 技术决策

- **手写实现，不依赖 RAG 框架** — 从 ingestion 到 evaluation 全部自行编码，每个环节的工程细节和调优空间完全透明
- **配置驱动，而非代码驱动** — 通过 YAML 切换实验变量（分块 / 检索 / 重排 / 拒答），避免改代码引入不可控因素
- **评测先行** — 先建立离线评测集和指标体系，再做消融实验，保证每次调优都有数据支撑

## 核心特性

| 特性                  | 描述                                                                                                                              |
| --------------------- | --------------------------------------------------------------------------------------------------------------------------------- |
| **12 组消融实验**     | 从 baseline 到 Query Enhancement，每组有独立 YAML 配置和评测结果                                                                  |
| **三类评测指标**      | 检索（Recall@k / MRR）· 答案质量（Faithfulness / Relevance，LLM-as-judge，`--quality`）· 端到端（Acceptance / Refusal / Latency） |
| **Query Enhancement** | 三种策略：多查询扩展（expansion）、组件名提取（self_query）、假设式生成（HyDE）                                                   |
| **混合检索**          | Dense（FAISS）+ Sparse（BM25）+ RRF 融合，Recall@5 达到 1.0                                                                       |
| **配置驱动**          | YAML 一键切换实验配置，`inv eval-retrieval --config configs/xxx.yaml` 即可复现                                                    |
| **失败归因**          | 8+ 详细案例：症状 → 原因 → 修复 → 验证                                                                                            |

## 系统架构

```text
                    用户问题
                        │
                        ▼
              ┌──────────────────┐
              │     查询增强      │  ← 多查询扩展 / 自查询 / HyDE
              └────────┬─────────┘
                       │
          ┌────────────┴────────────┐
          ▼                         ▼
    ┌──────────┐              ┌──────────┐
    │ 稠密检索 │               │ 稀疏检索 │
    │ (FAISS)  │              │  (BM25)  │
    └────┬─────┘              └────┬─────┘
         └───────────┬─────────────┘
                     ▼
              ┌──────────┐
              │ RRF 融合 │
              └────┬─────┘
                   ▼
            ┌──────────┐
            │   重排   │  ← Jina Reranker（可选）
            └────┬─────┘
                 ▼
           ┌──────────┐
           │   拒答   │  ← 阈值 / 边际差
           └────┬─────┘
                ▼
          ┌──────────┐
          │ LLM 生成 │  ← 引用 / 格式化
          └────┬─────┘
               ▼
             回答 + 引用
```

## 实验结果

以 [Ant Design Vue](https://github.com/vueComponent/ant-design-vue) 中文文档为数据源，55 条评测集（40 条 answerable + 15 条 unanswerable）。

### 检索指标（基础消融）

| Config       | Chunking | Retrieval | Rerank | Recall@5   | MRR    |
| ------------ | -------- | --------- | ------ | ---------- | ------ |
| baseline     | fixed    | dense     | -      | 0.9875     | 0.9125 |
| chunk_header | header   | dense     | -      | 0.9375     | 0.8403 |
| hybrid_rrf   | header   | hybrid    | -      | **1.0000** | 0.9313 |
| rerank       | header   | hybrid    | Jina   | 0.9625     | 0.7827 |

### 检索指标（Query Enhancement）

| Config            | QE Strategy    | Recall@1   | MRR        | Avg Latency |
| ----------------- | -------------- | ---------- | ---------- | ----------- |
| hybrid_rrf        | none           | 0.8125     | 0.9313     | 612 ms      |
| qe_expansion      | expansion      | 0.9125     | 0.9875     | 7705 ms     |
| **qe_self_query** | **self_query** | **0.9125** | **0.9875** | **1159 ms** |
| qe_hyde           | hyde           | 0.8375     | 0.9500     | 38572 ms    |

### 端到端指标（拒答策略）

| Config   | Refusal   | Acceptance Rate | False Answer | Avg Latency |
| -------- | --------- | --------------- | ------------ | ----------- |
| baseline | -         | 72.73%          | 100.00%      | 18071 ms    |
| refusal  | threshold | 67.27%          | 60.00%       | 11259 ms    |
| best     | margin    | 63.64%          | **40.00%**   | 9471 ms     |

> **口径说明：** Acceptance Rate 不评估答案内容质量，仅反映“可回答题未拒答 + 不可回答题正确拒答”的综合通过率。如需答案质量评估，请使用 `--quality` 参数启用 LLM-as-judge 评分。
> False Answer = 不可回答问题中未拒答的比例。
> E2E 数据来自本地实验运行，原始结果文件未包含在仓库中。可通过 `inv eval-e2e --config configs/<name>.yaml` 复现。

### 关键发现

- **hybrid_rrf** 检索最强（Recall@5 = 1.0），BM25 与 Dense 语义互补效果显著
- **qe_self_query** 是当前推荐配置：Recall@1 +0.10，MRR +0.06，延迟仅增 550ms
- **Rerank** 本轮未带来净收益，排序反而变差 — 详见[失败归因](docs/failure_cases.md)
- **Margin 拒答**将 False Answer 从 100% 降至 40%，代价是拒答更多（trade-off 记录在消融报告中）

> 完整实验结果见 [results/ablation_summary.md](results/ablation_summary.md)，失败案例见 [docs/failure_cases.md](docs/failure_cases.md)

## 快速开始

### 1. 安装依赖

```bash
python -m pip install invoke
inv setup
```

### 2. 配置环境变量

```bash
cp .env.example .env
# 编辑 .env，填入 LLM / Embedding API Key（支持 OpenAI / DeepSeek / Qwen 等兼容 API）
```

### 3. 准备数据源

```bash
git clone --depth 1 https://github.com/vueComponent/ant-design-vue.git raw/ant-design-vue
```

### 4. 运行 Pipeline

```bash
inv ingest                                          # 数据处理 → docs.jsonl
inv build-index --config configs/qe_self_query.yaml # 构建索引
inv ask --question "Button 怎么用？"                 # 问答
```

### 5. 运行评测

```bash
inv eval-retrieval --config configs/qe_self_query.yaml  # 检索评测
inv eval-e2e --config configs/qe_self_query.yaml        # 端到端评测
inv eval-e2e --config configs/qe_self_query.yaml --quality  # 端到端评测 + 答案质量评分（LLM Judge）
inv ablation                                             # 完整消融（6 组）
inv ablation-retrieval-qe                                # QE 消融（6 组）
```

macOS / Linux 也可使用 `make`：

```bash
make setup && make ingest && make build-index CONFIG=configs/qe_self_query.yaml
```

## 可用命令

```bash
inv --list                 # 查看所有命令
inv setup                  # 安装依赖
inv ingest                 # 数据处理 → docs.jsonl
inv build-index            # 构建索引 (--config configs/xxx.yaml)
inv ask                    # 问答 (--question "问题")
inv ask-debug              # 问答 + 调试报告
inv eval-retrieval         # 检索评测
inv eval-e2e               # 端到端评测
inv ablation               # 基础消融（6 组）
inv ablation-retrieval-qe  # QE 消融（6 组）
inv preview-chunks         # 分块预览
inv clean                  # 清理生成文件
inv test                   # 运行测试
inv lint                   # 代码检查
```

## 项目结构

```text
RAGForge/
├── src/raglab/                 # 核心实现
│   ├── data_pipeline/          #   数据摄入 + Markdown 解析
│   ├── indexing/               #   分块 + 嵌入 + FAISS / BM25 索引
│   ├── retrieval/              #   dense / sparse / hybrid / rerank / query enhance
│   ├── generation/             #   LLM 生成 + 提示词 + 拒答
│   ├── eval/                   #   评测框架（Recall@k / MRR / E2E / LLM Judge 质量评分）
│   └── demo/                   #   CLI 入口（Typer）
├── configs/                    # 12 组实验配置（YAML）
├── eval/                       # 评测数据集（antdv_eval.jsonl）
├── results/                    # 评测结果 + 消融汇总
├── tests/                      # 单元测试（10 个模块）
├── scripts/                    # 工具脚本
├── tasks.py                    # invoke 任务定义（跨平台）
└── .env.example                # 环境变量模板
```

## 评测数据集

- 评测集 `eval/antdv_eval.jsonl` 共 55 条，均为手工编写的问题
- **answerable（40 条）**：覆盖组件 API 属性、用法、跨组件配合等场景
- **unanswerable（15 条）**：故意设计的超出 Ant Design Vue 文档范围的问题（如 React 版本、Angular 支持等）
- `relevant_doc_ids` 基于 `normalize.py` 的稳定 doc_id 生成规则标注，可随 Ant Design Vue 仓库数据重建
- 问题内容为原创编写，不包含 Ant Design Vue 原文档的直接搬运

> 数据源 [Ant Design Vue](https://github.com/vueComponent/ant-design-vue) 采用 [MIT License](https://github.com/vueComponent/ant-design-vue/blob/master/LICENSE)。

## 配置说明

12 组实验配置位于 `configs/`：

### 基础消融（6 组）

| 配置文件          | 分块         | 检索         | Rerank | 拒答      |
| ----------------- | ------------ | ------------ | ------ | --------- |
| baseline.yaml     | fixed_size   | dense        | -      | -         |
| chunk_header.yaml | header_aware | dense        | -      | -         |
| hybrid_rrf.yaml   | header_aware | hybrid (RRF) | -      | -         |
| rerank.yaml       | header_aware | hybrid (RRF) | Jina   | -         |
| refusal.yaml      | header_aware | hybrid (RRF) | Jina   | threshold |
| best.yaml         | header_aware | hybrid (RRF) | Jina   | margin    |

### Query Enhancement（6 组）

| 配置文件                        | QE 策略    | 检索         | Rerank      | 拒答   |
| ------------------------------- | ---------- | ------------ | ----------- | ------ |
| dense_only_header.yaml          | none       | dense        | -           | -      |
| qe_expansion.yaml               | expansion  | hybrid (RRF) | -           | -      |
| qe_self_query.yaml              | self_query | hybrid (RRF) | -           | -      |
| qe_hyde.yaml                    | hyde       | dense        | -           | -      |
| qe_self_query_refusal.yaml      | self_query | hybrid (RRF) | -           | margin |
| qe_self_query_gated_rerank.yaml | self_query | hybrid (RRF) | Jina (门控) | -      |

> 当前推荐配置：`qe_self_query.yaml`（Recall@1 = 0.9125，MRR = 0.9875）

## 技术栈

| 组件      | 技术                     | 说明                             |
| --------- | ------------------------ | -------------------------------- |
| 向量检索  | FAISS                    | 稠密向量索引                     |
| 稀疏检索  | rank-bm25 + jieba        | BM25 关键词检索（中文分词）      |
| LLM       | OpenAI Compatible        | 支持 OpenAI / DeepSeek / Qwen 等 |
| Embedding | text-embedding-3-small   | OpenAI 兼容向量化接口            |
| Reranker  | Jina Reranker            | 跨语言重排序（可选）             |
| CLI       | Typer + Rich             | 终端交互与格式化输出             |
| 任务管理  | invoke                   | 跨平台命令编排                   |
| 配置      | pydantic-settings + YAML | 类型安全的配置管理               |

## 环境要求

- Python 3.11+
- OpenAI API 或兼容服务的访问权限
- （可选）Jina Reranker API（仅 rerank 配置需要）

## Roadmap

- [ ] 支持更多数据源（API 文档、HTML 页面）
- [x] Generation 质量评测（LLM Judge 自动评分）
- [ ] 拒答信号优化（当前 retrieval-score 方案灵敏度不足）
- [ ] 适配更多向量库（Milvus / pgvector）
- [ ] Streaming 输出

## 贡献

欢迎贡献！请提交 Pull Request 或 Issue。

## 许可证

MIT License — 详见 [LICENSE](LICENSE)

## 致谢

- [Ant Design Vue](https://github.com/vueComponent/ant-design-vue) — 提供实验数据源
- [FAISS](https://github.com/facebookresearch/faiss) — 高效向量检索
- [Jina AI](https://jina.ai) — 多语言 Reranker
