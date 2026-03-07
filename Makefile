.PHONY: help setup ingest build-index ask ask-debug preview-chunks \
       eval-retrieval eval-e2e ablation \
       check-embed check-rerank check-llm \
       clean clean-all test lint format

# Cross-platform wrapper around invoke tasks (see tasks.py).
#
# Windows users: prefer `inv <task>` from this directory.
# macOS/Linux users: `make <target>` delegates to invoke.
#
# Bootstrap:
#   python -m pip install invoke
#   inv --list

PY ?= python3
INVOKE ?= $(PY) -m invoke

CONFIG ?= configs/baseline.yaml
INDEX ?= data/index
Q ?= "Button 组件怎么使用？"

help:
	@echo "RAG 调优模板 - 可用命令:"
	@echo ""
	@echo "  make setup            安装依赖 (venv + pip install)"
	@echo "  make ingest           处理数据 -> docs.jsonl"
	@echo "  make build-index      构建索引 (CONFIG=configs/xxx.yaml)"
	@echo "  make ask              问答 (Q=\"问题\" CONFIG=xxx)"
	@echo "  make ask-debug        问答 + 调试报告 -> results/ask/"
	@echo "  make preview-chunks   分块预览"
	@echo ""
	@echo "  make eval-retrieval   检索评测 (Recall/MRR)"
	@echo "  make eval-e2e         端到端评测 (E2E)"
	@echo "  make ablation         运行完整消融实验 (6 组配置)"
	@echo ""
	@echo "  make check-embed      验证 Embedding API 连接"
	@echo "  make check-rerank     验证 Reranker API 连接"
	@echo "  make check-llm        验证 LLM API 连接"
	@echo ""
	@echo "  make clean            清理生成文件"
	@echo "  make clean-all        清理生成文件 + 虚拟环境"
	@echo "  make test             运行测试"
	@echo "  make lint             代码检查 (ruff)"
	@echo "  make format           代码格式化 (ruff)"

setup:
	@$(INVOKE) setup

ingest:
	@$(INVOKE) ingest

build-index:
	@$(INVOKE) build-index --config $(CONFIG) --index $(INDEX)

ask:
	@$(INVOKE) ask --question $(Q) --config $(CONFIG) --index $(INDEX)

ask-debug:
	@$(INVOKE) ask-debug --question $(Q) --config $(CONFIG) --index $(INDEX)

preview-chunks:
	@$(INVOKE) preview-chunks --config $(CONFIG)

eval-retrieval:
	@$(INVOKE) eval-retrieval --config $(CONFIG) --index $(INDEX)

eval-e2e:
	@$(INVOKE) eval-e2e --config $(CONFIG) --index $(INDEX)

ablation:
	@$(INVOKE) ablation

check-embed:
	@$(INVOKE) check-embed

check-rerank:
	@$(INVOKE) check-rerank

check-llm:
	@$(INVOKE) check-llm

clean:
	@$(INVOKE) clean

clean-all:
	@$(INVOKE) clean-all

test:
	@$(INVOKE) test

lint:
	@$(INVOKE) lint

format:
	@$(INVOKE) format
