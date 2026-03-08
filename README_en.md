<div align="center">

# RAGForge

### Reproducible RAG Tuning Experiment Template

A complete pipeline from data processing to evaluation, with 12 ablation experiments, a full evaluation framework, and failure case analysis<br>
No LangChain / LlamaIndex dependency — every component is hand-written and independently controllable

[中文文档](README.md) | English

---

[![CI](https://github.com/adi0754/RAGForge/actions/workflows/ci.yml/badge.svg)](https://github.com/adi0754/RAGForge/actions)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.11+-3776AB.svg)](https://python.org)
[![FAISS](https://img.shields.io/badge/FAISS-Vector%20Search-blue)](https://github.com/facebookresearch/faiss)
[![OpenAI Compatible](https://img.shields.io/badge/LLM-OpenAI%20Compatible-412991)](https://openai.com)

</div>

---

## Project Background

> RAG (Retrieval-Augmented Generation) is the most common production architecture for LLM applications, yet most RAG projects stop at the "running demo" stage —
> lacking systematic evaluation, ablation experiments, and failure analysis. RAGForge provides a complete tuning experiment template:
> from data processing to evaluation loop, every component is independently controllable, and every tuning step is data-driven, quantifiable, and reproducible.

```text
       Most RAG Projects                     RAGForge
┌──────────────────────────┐      ┌──────────────────────────┐
│ Get demo working, done     │      │ Demo + Eval + Ablation     │
│ Tune by intuition,         │      │ + Failure Analysis          │
│ no offline evaluation      │      │ Offline eval set + metrics  │
│                            │      │                             │
│ Output: a working QA bot   │      │ Output: experiment matrix   │
│ Problem: no idea what to   │      │         + failure analysis  │
│          optimize next     │      │ Value: know the cost and    │
│                            │      │        gain of every step   │
└──────────────────────────┘      └──────────────────────────┘
```

## Technical Decisions

- **Hand-written, no RAG framework dependency** — From ingestion to evaluation, everything is coded from scratch. Engineering details and tuning levers are fully transparent at every stage
- **Config-driven, not code-driven** — Switch experiment variables (chunking / retrieval / reranking / refusal) via YAML, avoiding uncontrolled changes from modifying code
- **Evaluation first** — Build offline evaluation sets and metrics before running ablation experiments, ensuring every tuning step is backed by data

## Key Features

| Feature                     | Description                                                                                                                                     |
| --------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------- |
| **12 Ablation Experiments** | From baseline to Query Enhancement, each with independent YAML config and evaluation results                                                    |
| **Three Types of Metrics**  | Retrieval (Recall@k / MRR) · Answer quality (Faithfulness / Relevance, LLM-as-judge, `--quality`) · End-to-end (Acceptance / Refusal / Latency) |
| **Query Enhancement**       | Three strategies: multi-query expansion, component name extraction (self_query), hypothetical generation (HyDE)                                 |
| **Hybrid Retrieval**        | Dense (FAISS) + Sparse (BM25) + RRF fusion, achieving Recall@5 of 1.0                                                                           |
| **Config-Driven**           | Switch experiment configs with YAML, `inv eval-retrieval --config configs/xxx.yaml` to reproduce                                                |
| **Failure Analysis**        | 8+ detailed cases: Symptom → Cause → Fix → Verification                                                                                         |

## System Architecture

```text
                      Query
                        │
                        ▼
              ┌──────────────────┐
              │  Query Enhance   │  ← expansion / self_query / hyde
              └────────┬─────────┘
                       │
          ┌────────────┴────────────┐
          ▼                         ▼
    ┌──────────┐              ┌──────────┐
    │  Dense   │              │  Sparse  │
    │ (FAISS)  │              │  (BM25)  │
    └────┬─────┘              └────┬─────┘
         └───────────┬─────────────┘
                     ▼
              ┌──────────┐
              │ RRF Merge │
              └────┬─────┘
                   ▼
            ┌──────────┐
            │  Rerank   │  ← Jina Reranker (optional)
            └────┬─────┘
                 ▼
           ┌──────────┐
           │  Refusal  │  ← threshold / margin
           └────┬─────┘
                ▼
          ┌──────────┐
          │  LLM Gen  │  ← citation + formatting
          └────┬─────┘
               ▼
         Answer + Citations
```

## Experiment Results

Using [Ant Design Vue](https://github.com/vueComponent/ant-design-vue) Chinese documentation as data source, 55 evaluation items (40 answerable + 15 unanswerable).

### Retrieval Metrics (Basic Ablation)

| Config       | Chunking | Retrieval | Rerank | Recall@5   | MRR    |
| ------------ | -------- | --------- | ------ | ---------- | ------ |
| baseline     | fixed    | dense     | -      | 0.9875     | 0.9125 |
| chunk_header | header   | dense     | -      | 0.9375     | 0.8403 |
| hybrid_rrf   | header   | hybrid    | -      | **1.0000** | 0.9313 |
| rerank       | header   | hybrid    | Jina   | 0.9625     | 0.7827 |

### Retrieval Metrics (Query Enhancement)

| Config            | QE Strategy    | Recall@1   | MRR        | Avg Latency |
| ----------------- | -------------- | ---------- | ---------- | ----------- |
| hybrid_rrf        | none           | 0.8125     | 0.9313     | 612 ms      |
| qe_expansion      | expansion      | 0.9125     | 0.9875     | 7705 ms     |
| **qe_self_query** | **self_query** | **0.9125** | **0.9875** | **1159 ms** |
| qe_hyde           | hyde           | 0.8375     | 0.9500     | 38572 ms    |

### End-to-End Metrics (Refusal Strategy)

| Config   | Refusal   | Acceptance Rate | False Answer | Avg Latency |
| -------- | --------- | --------------- | ------------ | ----------- |
| baseline | -         | 72.73%          | 100.00%      | 18071 ms    |
| refusal  | threshold | 67.27%          | 60.00%       | 11259 ms    |
| best     | margin    | 63.64%          | **40.00%**   | 9471 ms     |

> **Metric Note:** Acceptance Rate does not assess answer content quality — it only reflects the combined pass rate of "answerable questions not refused + unanswerable questions correctly refused." For answer quality assessment, use the `--quality` flag to enable LLM-as-judge scoring.
> False Answer = percentage of unanswerable questions that were not refused.
> E2E data comes from local experiment runs; raw result files are not included in the repository. Reproduce via `inv eval-e2e --config configs/<name>.yaml`.

### Key Findings

- **hybrid_rrf** has the strongest retrieval (Recall@5 = 1.0) — BM25 and Dense complement each other significantly
- **qe_self_query** is the recommended config: Recall@1 +0.10, MRR +0.06, latency increase only 550ms
- **Rerank** did not bring net gains in this round — ranking actually worsened. See [failure analysis](docs/failure_cases.md)
- **Margin refusal** reduces False Answer from 100% to 40%, at the cost of refusing more questions (trade-off documented in ablation report)

> Full experiment results: [results/ablation_summary.md](results/ablation_summary.md), failure cases: [docs/failure_cases.md](docs/failure_cases.md)

## Quick Start

### 1. Install Dependencies

```bash
python -m pip install invoke
inv setup
```

### 2. Configure Environment Variables

```bash
cp .env.example .env
# Edit .env, fill in LLM / Embedding API Key (supports OpenAI / DeepSeek / Qwen compatible APIs)
```

### 3. Prepare Data Source

```bash
git clone --depth 1 https://github.com/vueComponent/ant-design-vue.git raw/ant-design-vue
```

### 4. Run Pipeline

```bash
inv ingest                                          # Data processing → docs.jsonl
inv build-index --config configs/qe_self_query.yaml # Build index
inv ask --question "How to use Button?"              # Q&A
```

### 5. Run Evaluation

```bash
inv eval-retrieval --config configs/qe_self_query.yaml  # Retrieval evaluation
inv eval-e2e --config configs/qe_self_query.yaml        # End-to-end evaluation
inv eval-e2e --config configs/qe_self_query.yaml --quality  # E2E + answer quality scoring (LLM Judge)
inv ablation                                             # Full ablation (6 configs)
inv ablation-retrieval-qe                                # QE ablation (6 configs)
```

macOS / Linux users can also use `make`:

```bash
make setup && make ingest && make build-index CONFIG=configs/qe_self_query.yaml
```

## Available Commands

```bash
inv --list                 # List all commands
inv setup                  # Install dependencies
inv ingest                 # Data processing → docs.jsonl
inv build-index            # Build index (--config configs/xxx.yaml)
inv ask                    # Q&A (--question "question")
inv ask-debug              # Q&A + debug report
inv eval-retrieval         # Retrieval evaluation
inv eval-e2e               # End-to-end evaluation
inv ablation               # Basic ablation (6 configs)
inv ablation-retrieval-qe  # QE ablation (6 configs)
inv preview-chunks         # Chunk preview
inv clean                  # Clean generated files
inv test                   # Run tests
inv lint                   # Code linting
```

## Project Structure

```text
RAGForge/
├── src/raglab/                 # Core implementation
│   ├── data_pipeline/          #   Data ingestion + Markdown parsing
│   ├── indexing/               #   Chunking + Embedding + FAISS / BM25 index
│   ├── retrieval/              #   dense / sparse / hybrid / rerank / query enhance
│   ├── generation/             #   LLM generation + prompts + refusal
│   ├── eval/                   #   Evaluation framework (Recall@k / MRR / E2E / LLM Judge)
│   └── demo/                   #   CLI entry point (Typer)
├── configs/                    # 12 experiment configs (YAML)
├── eval/                       # Evaluation dataset (antdv_eval.jsonl)
├── results/                    # Evaluation results + ablation summary
├── tests/                      # Unit tests (10 modules)
├── scripts/                    # Utility scripts
├── tasks.py                    # invoke task definitions (cross-platform)
└── .env.example                # Environment variable template
```

## Evaluation Dataset

- Evaluation set `eval/antdv_eval.jsonl` contains 55 hand-written questions
- **answerable (40)**: Covering component API properties, usage, cross-component interactions, etc.
- **unanswerable (15)**: Deliberately designed questions outside the Ant Design Vue documentation scope (e.g., React version, Angular support, etc.)
- `relevant_doc_ids` are annotated based on the stable doc_id generation rules from `normalize.py`, and can be rebuilt with the Ant Design Vue repository data
- Question content is originally written and does not copy directly from Ant Design Vue documentation

> Data source [Ant Design Vue](https://github.com/vueComponent/ant-design-vue) is under [MIT License](https://github.com/vueComponent/ant-design-vue/blob/master/LICENSE).

## Configuration Guide

12 experiment configs are in `configs/`:

### Basic Ablation (6 configs)

| Config File       | Chunking     | Retrieval    | Rerank | Refusal   |
| ----------------- | ------------ | ------------ | ------ | --------- |
| baseline.yaml     | fixed_size   | dense        | -      | -         |
| chunk_header.yaml | header_aware | dense        | -      | -         |
| hybrid_rrf.yaml   | header_aware | hybrid (RRF) | -      | -         |
| rerank.yaml       | header_aware | hybrid (RRF) | Jina   | -         |
| refusal.yaml      | header_aware | hybrid (RRF) | Jina   | threshold |
| best.yaml         | header_aware | hybrid (RRF) | Jina   | margin    |

### Query Enhancement (6 configs)

| Config File                     | QE Strategy | Retrieval    | Rerank       | Refusal |
| ------------------------------- | ----------- | ------------ | ------------ | ------- |
| dense_only_header.yaml          | none        | dense        | -            | -       |
| qe_expansion.yaml               | expansion   | hybrid (RRF) | -            | -       |
| qe_self_query.yaml              | self_query  | hybrid (RRF) | -            | -       |
| qe_hyde.yaml                    | hyde        | dense        | -            | -       |
| qe_self_query_refusal.yaml      | self_query  | hybrid (RRF) | -            | margin  |
| qe_self_query_gated_rerank.yaml | self_query  | hybrid (RRF) | Jina (gated) | -       |

> Recommended config: `qe_self_query.yaml` (Recall@1 = 0.9125, MRR = 0.9875)

## Tech Stack

| Component        | Technology               | Description                                   |
| ---------------- | ------------------------ | --------------------------------------------- |
| Dense Retrieval  | FAISS                    | Dense vector indexing                         |
| Sparse Retrieval | rank-bm25 + jieba        | BM25 keyword retrieval (Chinese tokenization) |
| LLM              | OpenAI Compatible        | Supports OpenAI / DeepSeek / Qwen, etc.       |
| Embedding        | text-embedding-3-small   | OpenAI-compatible embedding API               |
| Reranker         | Jina Reranker            | Cross-lingual reranking (optional)            |
| CLI              | Typer + Rich             | Terminal interaction and formatted output     |
| Task Runner      | invoke                   | Cross-platform command orchestration          |
| Config           | pydantic-settings + YAML | Type-safe configuration management            |

## Requirements

- Python 3.11+
- OpenAI API or compatible service access
- (Optional) Jina Reranker API (only needed for rerank configs)

## Roadmap

- [ ] Support more data sources (API docs, HTML pages)
- [x] Generation quality evaluation (LLM Judge auto-scoring)
- [ ] Refusal signal optimization (current retrieval-score approach lacks sensitivity)
- [ ] Support more vector stores (Milvus / pgvector)
- [ ] Streaming output

## Contributing

Contributions are welcome! Please submit a Pull Request or Issue.

## License

MIT License — See [LICENSE](LICENSE)

## Acknowledgments

- [Ant Design Vue](https://github.com/vueComponent/ant-design-vue) — Experiment data source
- [FAISS](https://github.com/facebookresearch/faiss) — Efficient vector retrieval
- [Jina AI](https://jina.ai) — Multilingual Reranker
