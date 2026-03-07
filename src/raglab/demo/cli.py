"""RAG 调优模板 CLI。"""

from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console
from rich.panel import Panel

from raglab.retrieval.hybrid import reciprocal_rank_fusion

app = typer.Typer(name="raglab", help="RAG 调优模板 CLI - Week 2")
console = Console()
SELF_QUERY_POOL_MULTIPLIER = 3


def _get_final_top_k(cfg) -> int:
    """根据检索模式返回最终保留的结果数。"""
    if cfg.retrieval.mode == "sparse":
        return cfg.retrieval.sparse_top_k
    if cfg.retrieval.mode == "dense":
        return cfg.retrieval.dense_top_k
    return max(cfg.retrieval.dense_top_k, cfg.retrieval.sparse_top_k)


def _resolve_e2e_output_path(config: Path, output: Path | None) -> Path:
    """返回 E2E 评测输出路径；未指定时按配置文件名生成。"""
    if output is not None:
        return output
    return Path(f"results/e2e_{config.stem}.jsonl")


def _build_retriever(cfg, index_dir: Path):
    """根据配置加载检索器。"""
    from raglab.indexing.bm25 import BM25Index
    from raglab.indexing.build_faiss import FaissIndex
    from raglab.indexing.embeddings import create_embedding_client
    from raglab.retrieval.dense import DenseRetriever
    from raglab.retrieval.hybrid import HybridRetriever
    from raglab.retrieval.sparse import SparseRetriever

    dense = None
    if cfg.retrieval.mode in ("dense", "hybrid"):
        faiss_index = FaissIndex.load(index_dir)
        embed_client = create_embedding_client()
        dense = DenseRetriever(faiss_index, embed_client)

    if cfg.retrieval.mode == "dense":
        return dense

    if cfg.retrieval.mode == "sparse":
        return SparseRetriever(BM25Index.load(index_dir / "bm25.pkl"))

    if dense is None:
        raise RuntimeError("dense retriever is required for hybrid mode")

    sparse = SparseRetriever(BM25Index.load(index_dir / "bm25.pkl"))
    return HybridRetriever(
        dense_retriever=dense,
        sparse_retriever=sparse,
        rrf_k=cfg.retrieval.rrf_k,
    )


def _create_enhancer(cfg, docs_file: Path = Path("data/processed/docs.jsonl")):
    """根据配置创建 QueryEnhancer。"""
    import json

    from raglab.generation.llm import create_llm_client
    from raglab.retrieval.query_enhance import QueryEnhancer

    if cfg.query_enhance.strategy == "none":
        return QueryEnhancer(strategy="none")

    known_components: set[str] = set()
    if cfg.query_enhance.strategy == "self_query" and docs_file.exists():
        with open(docs_file, encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                doc = json.loads(line)
                metadata = doc.get("metadata", {})
                if not isinstance(metadata, dict):
                    continue
                component = str(metadata.get("component", "")).strip().lower()
                if component:
                    known_components.add(component)

    return QueryEnhancer(
        strategy=cfg.query_enhance.strategy,
        llm_client=create_llm_client(),
        num_variants=cfg.query_enhance.num_variants,
        known_components=known_components,
    )


def _retrieve_with_qe(
    query: str,
    retriever,
    cfg,
    enhancer=None,
    reranker=None,
    qe_audit: dict | None = None,
) -> list[dict]:
    """执行 Query Enhancement + 检索 + 可选 rerank。"""
    from raglab.retrieval.query_enhance import QueryEnhanceResult, apply_component_filter

    qe_result = (
        enhancer.enhance(query)
        if enhancer and getattr(enhancer, "strategy", "none") != "none"
        else QueryEnhanceResult(queries=[query])
    )
    final_top_k = _get_final_top_k(cfg)
    pool_multiplier = SELF_QUERY_POOL_MULTIPLIER if qe_result.component_filter else 1

    def single_retrieve(single_query: str, multiplier: int = 1) -> list[dict]:
        if cfg.retrieval.mode == "hybrid":
            dense_top_k = cfg.retrieval.dense_top_k * multiplier
            sparse_top_k = cfg.retrieval.sparse_top_k * multiplier
            results = retriever.search(
                single_query,
                dense_top_k=dense_top_k,
                sparse_top_k=sparse_top_k,
                final_top_k=max(dense_top_k, sparse_top_k),
            )
        else:
            top_k = (
                cfg.retrieval.sparse_top_k
                if cfg.retrieval.mode == "sparse"
                else cfg.retrieval.dense_top_k
            ) * multiplier
            results = retriever.search(single_query, top_k=top_k)

        normalized_results: list[dict] = []
        for item in results:
            normalized = dict(item)
            if "id" in normalized and "doc_id" not in normalized:
                normalized["doc_id"] = normalized["id"]
            normalized_results.append(normalized)
        return normalized_results

    if len(qe_result.queries) > 1:
        result_lists = [single_retrieve(single_query) for single_query in qe_result.queries]
        results = reciprocal_rank_fusion(result_lists, k=cfg.query_enhance.qe_rrf_k)[:final_top_k]
    elif qe_result.hyde_query:
        normal_results = single_retrieve(qe_result.queries[0])
        dense_retriever = getattr(retriever, "__dict__", {}).get("dense_retriever")
        if dense_retriever is None and cfg.retrieval.mode != "sparse":
            dense_retriever = retriever

        if dense_retriever is None:
            results = normal_results
        else:
            hyde_results = dense_retriever.search(
                qe_result.hyde_query,
                top_k=cfg.retrieval.dense_top_k,
            )
            normalized_hyde_results: list[dict] = []
            for item in hyde_results:
                normalized = dict(item)
                if "id" in normalized and "doc_id" not in normalized:
                    normalized["doc_id"] = normalized["id"]
                normalized_hyde_results.append(normalized)
            results = reciprocal_rank_fusion(
                [normal_results, normalized_hyde_results],
                k=cfg.query_enhance.qe_rrf_k,
            )[:final_top_k]
    else:
        results = single_retrieve(qe_result.queries[0], multiplier=pool_multiplier)

    if qe_result.component_filter:
        min_coverage = (
            1
            if len(qe_result.component_filter) == 1
            else min(
                2,
                len(qe_result.component_filter),
            )
        )
        results = apply_component_filter(
            results,
            qe_result.component_filter,
            filter_mode=qe_result.filter_mode,
            min_coverage=min_coverage,
        )[:final_top_k]

    if reranker and cfg.retrieval.use_rerank:
        skip_rerank = getattr(cfg.retrieval, "gated_rerank", False) and bool(
            qe_result.component_filter
        )
        if not skip_rerank:
            results = reranker.rerank(query, results, top_n=min(len(results), 10))

    if qe_audit is not None:
        strategy = getattr(enhancer, "strategy", "none") if enhancer else "none"
        qe_audit.clear()
        if strategy != "none":
            qe_audit.update(
                {
                    "strategy": strategy,
                    "queries": qe_result.queries,
                    "component_filter": qe_result.component_filter,
                    "used_fallback": qe_result.used_fallback,
                    "llm_model": getattr(getattr(enhancer, "llm_client", None), "model", ""),
                    "prompt_version": getattr(enhancer, "prompt_version", ""),
                }
            )

    return results


@app.command()
def ingest(
    source_dir: Path = typer.Option(
        Path("raw/ant-design-vue"),
        "--source",
        "-s",
        help="源文件目录",
    ),
    output: Path = typer.Option(
        Path("data/processed/docs.jsonl"),
        "--output",
        "-o",
        help="输出 JSONL 文件",
    ),
):
    """数据处理：从 Markdown 生成 docs.jsonl"""
    from raglab.data_pipeline.ingest import ingest_documents

    console.print(f"[bold]Processing documents from[/bold] {source_dir}")
    count = ingest_documents(source_dir, output)
    console.print(f"[green]OK[/green] Processed {count} documents -> {output}")


@app.command("build-index")
def build_index(
    config: Path = typer.Option(
        Path("configs/baseline.yaml"),
        "--config",
        "-c",
        help="配置文件路径",
    ),
    docs_file: Path = typer.Option(
        Path("data/processed/docs.jsonl"),
        "--docs",
        "-d",
        help="输入 docs.jsonl 文件",
    ),
    index_dir: Path = typer.Option(
        Path("data/index"),
        "--index",
        "-i",
        help="索引输出目录",
    ),
):
    """构建索引：chunking -> embedding -> FAISS/BM25（Week2: dense/sparse/hybrid）"""
    import json

    from raglab.indexing.bm25 import BM25Index
    from raglab.indexing.build_faiss import build_faiss_index
    from raglab.indexing.chunking import chunk_fixed_size, chunk_header_aware
    from raglab.indexing.embeddings import create_embedding_client
    from raglab.settings import PipelineConfig

    console.print(f"[bold]Building index with config:[/bold] {config}")

    cfg = PipelineConfig.from_yaml(config)

    def chunk_fn(text: str) -> list[str]:
        if cfg.chunking.strategy == "header_aware":
            return list(
                chunk_header_aware(text, cfg.chunking.chunk_size, cfg.chunking.chunk_overlap)
            )
        return list(chunk_fixed_size(text, cfg.chunking.chunk_size, cfg.chunking.chunk_overlap))

    index_dir.mkdir(parents=True, exist_ok=True)

    if cfg.retrieval.mode in ("dense", "hybrid"):
        embed_client = create_embedding_client()
        build_faiss_index(
            docs_file=docs_file,
            index_dir=index_dir,
            embed_fn=embed_client.embed,
            chunk_fn=chunk_fn,
            dimension=embed_client.dimension,
        )

    if cfg.retrieval.mode in ("sparse", "hybrid"):
        documents: list[dict] = []
        chunk_id = 0
        with open(docs_file, encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                doc = json.loads(line)
                for chunk_text in chunk_fn(doc.get("text", "")):
                    documents.append(
                        {
                            "id": str(chunk_id),
                            "doc_id": doc.get("id", ""),
                            "text": chunk_text,
                            "metadata": doc.get("metadata", {}),
                        }
                    )
                    chunk_id += 1

        bm25 = BM25Index.from_documents(documents)
        bm25.save(index_dir / "bm25.pkl")

    console.print(f"[green]OK[/green] Index built -> {index_dir}")


@app.command()
def ask(
    question: str = typer.Argument(..., help="问题"),
    config: Path = typer.Option(
        Path("configs/baseline.yaml"),
        "--config",
        "-c",
        help="配置文件路径",
    ),
    index_dir: Path = typer.Option(
        Path("data/index"),
        "--index",
        "-i",
        help="索引目录",
    ),
):
    """问答：检索 + 生成"""
    from raglab.generation.answer import AnswerGenerator
    from raglab.generation.llm import create_llm_client
    from raglab.generation.refusal import RefusalChecker, get_refusal_message
    from raglab.retrieval.rerank import create_reranker
    from raglab.settings import PipelineConfig

    cfg = PipelineConfig.from_yaml(config)
    retriever = _build_retriever(cfg, index_dir)
    enhancer = _create_enhancer(cfg)
    reranker = create_reranker() if cfg.retrieval.use_rerank else None

    llm_client = create_llm_client()
    generator = AnswerGenerator(llm_client)

    console.print("[dim]Searching...[/dim]")
    results = _retrieve_with_qe(question, retriever, cfg, enhancer, reranker)

    if cfg.refusal.enabled:
        checker = RefusalChecker(
            strategy=cfg.refusal.strategy,
            threshold=cfg.refusal.threshold,
            margin=cfg.refusal.margin,
        )
        scores = [r.get("rerank_score", r.get("score", 0.0)) for r in results]
        if checker.should_refuse(scores):
            console.print(Panel(get_refusal_message(), title="回答", border_style="yellow"))
            return

    console.print("[dim]Generating...[/dim]")
    answer_result = generator.generate(question, results[:5])
    console.print(Panel(answer_result["answer"], title="回答", border_style="green"))

    if answer_result["citations"]:
        console.print(f"\n[dim]Citations: {answer_result['citations']}[/dim]")


@app.command("eval-retrieval")
def eval_retrieval(
    config: Path = typer.Option(Path("configs/baseline.yaml"), "--config", "-c"),
    eval_file: Path = typer.Option(Path("eval/antdv_eval.jsonl"), "--eval-file", "-e"),
    index_dir: Path = typer.Option(Path("data/index"), "--index", "-i"),
):
    """检索评测：Recall@k, MRR"""
    from raglab.eval.run_retrieval_eval import run_retrieval_eval
    from raglab.retrieval.rerank import create_reranker
    from raglab.settings import PipelineConfig

    cfg = PipelineConfig.from_yaml(config)
    retriever = _build_retriever(cfg, index_dir)
    enhancer = _create_enhancer(cfg)
    reranker = create_reranker() if cfg.retrieval.use_rerank else None
    qe_audit: dict = {}

    def retrieve_fn(query: str) -> list[dict]:
        return _retrieve_with_qe(
            query,
            retriever,
            cfg,
            enhancer,
            reranker,
            qe_audit=qe_audit,
        )

    def audit_getter() -> dict:
        return dict(qe_audit)

    jsonl_path = Path(f"results/retrieval_{config.stem}.jsonl")
    summary = run_retrieval_eval(
        eval_file,
        retrieve_fn,
        output_file=jsonl_path,
        audit_getter=audit_getter,
    )

    md_path = Path(f"results/retrieval_{config.stem}.md")
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_lines = [
        f"# Retrieval Evaluation: `{config.name}`",
        "",
        "| Metric | Value |",
        "|---|---:|",
        f"| num_questions | {summary.get('num_questions', 0)} |",
        f"| avg_recall_at_1 | {summary.get('avg_recall_at_1', 0):.4f} |",
        f"| avg_recall_at_5 | {summary.get('avg_recall_at_5', 0):.4f} |",
        f"| avg_recall_at_10 | {summary.get('avg_recall_at_10', 0):.4f} |",
        f"| avg_mrr | {summary.get('avg_mrr', 0):.4f} |",
        f"| avg_latency_ms | {summary.get('avg_latency_ms', 0):.1f} |",
        f"| fallback_rate | {summary.get('fallback_rate', 0):.4f} |",
    ]
    per_cat = summary.get("per_category", {})
    if per_cat:
        md_lines.append("")
        md_lines.append("## Per-Category Breakdown")
        md_lines.append("")
        md_lines.append("| Category | N | R@1 | R@5 | R@10 | MRR | Latency(ms) | fallback_rate |")
        md_lines.append("|---|---:|---:|---:|---:|---:|---:|---:|")
        for cat, vals in sorted(per_cat.items()):
            md_lines.append(
                f"| {cat} | {vals['num_questions']} "
                f"| {vals['avg_recall_at_1']:.4f} "
                f"| {vals['avg_recall_at_5']:.4f} "
                f"| {vals['avg_recall_at_10']:.4f} "
                f"| {vals['avg_mrr']:.4f} "
                f"| {vals['avg_latency_ms']:.1f} "
                f"| {vals['fallback_rate']:.4f} |"
            )
    md_lines.append("")
    md_lines.append(f"- details: `{jsonl_path}`")
    md_path.write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    console.print(Panel(str(summary), title="Retrieval Summary", border_style="cyan"))


@app.command("eval-e2e")
def eval_e2e(
    config: Path = typer.Option(Path("configs/baseline.yaml"), "--config", "-c"),
    eval_file: Path = typer.Option(Path("eval/antdv_eval.jsonl"), "--eval-file", "-e"),
    index_dir: Path = typer.Option(Path("data/index"), "--index", "-i"),
    output: Path | None = typer.Option(
        None,
        "--output",
        "-o",
        help="输出文件路径（默认 results/e2e_{config_stem}.jsonl）",
    ),
    quality: bool = typer.Option(False, "--quality", help="启用 LLM-as-judge 答案质量评分"),
):
    """端到端评测：检索 +（可选拒答）+ 生成"""
    from raglab.generation.answer import AnswerGenerator
    from raglab.generation.llm import create_llm_client
    from raglab.generation.refusal import RefusalChecker, get_refusal_message
    from raglab.eval.run_e2e_eval import run_e2e_eval
    from raglab.retrieval.rerank import create_reranker
    from raglab.settings import PipelineConfig

    cfg = PipelineConfig.from_yaml(config)
    output = _resolve_e2e_output_path(config, output)
    retriever = _build_retriever(cfg, index_dir)
    enhancer = _create_enhancer(cfg)
    reranker = create_reranker() if cfg.retrieval.use_rerank else None
    generator = AnswerGenerator(create_llm_client())

    def rag_fn(query: str) -> dict:
        results = _retrieve_with_qe(query, retriever, cfg, enhancer, reranker)

        if cfg.refusal.enabled:
            checker = RefusalChecker(
                strategy=cfg.refusal.strategy,
                threshold=cfg.refusal.threshold,
                margin=cfg.refusal.margin,
            )
            scores = [r.get("rerank_score", r.get("score", 0.0)) for r in results]
            if checker.should_refuse(scores):
                return {"answer": get_refusal_message(), "is_refused": True, "contexts": []}

        answer = generator.generate(query, results[:5])["answer"]
        return {"answer": answer, "is_refused": False, "contexts": results[:5]}

    judge_fn = None
    if quality:
        from raglab.eval.llm_metrics import score_faithfulness, score_relevance

        judge_llm = create_llm_client()

        def judge_fn(question: str, answer: str, contexts: list[dict]) -> dict:
            context_text = "\n\n".join(c.get("text", "") for c in contexts)
            return {
                "faithfulness": score_faithfulness(question, answer, context_text, judge_llm),
                "relevance": score_relevance(question, answer, judge_llm),
            }

    summary = run_e2e_eval(eval_file, rag_fn, output_file=output, judge_fn=judge_fn)
    console.print(Panel(str(summary), title="E2E Summary", border_style="cyan"))


@app.command("preview-chunks")
def preview_chunks(
    config: Path = typer.Option(
        Path("configs/baseline.yaml"),
        "--config",
        "-c",
        help="配置文件路径",
    ),
    docs_file: Path = typer.Option(
        Path("data/processed/docs.jsonl"),
        "--docs",
        "-d",
        help="输入 docs.jsonl 文件",
    ),
    doc_id: str = typer.Option(
        "",
        "--doc-id",
        help="只预览指定文档 ID 的分片（多个用逗号分隔，如 --doc-id a,b）",
    ),
    limit: int = typer.Option(
        0,
        "--limit",
        "-n",
        help="最多显示的分片数量 (0=全部)",
    ),
    output: Path = typer.Option(
        None,
        "--output",
        "-o",
        help="导出报告路径 (.md 或 .html)",
    ),
):
    """预览分片结果：查看 chunking 配置产生的块内容和统计信息"""
    from raglab.indexing.chunk_preview import (
        build_chunk_list,
        compute_chunk_stats,
        generate_html_report,
        generate_markdown_report,
    )
    from raglab.indexing.chunking import chunk_fixed_size, chunk_header_aware
    from raglab.settings import PipelineConfig

    cfg = PipelineConfig.from_yaml(config)

    def chunk_fn(text: str) -> list[str]:
        if cfg.chunking.strategy == "header_aware":
            return list(
                chunk_header_aware(text, cfg.chunking.chunk_size, cfg.chunking.chunk_overlap)
            )
        return list(chunk_fixed_size(text, cfg.chunking.chunk_size, cfg.chunking.chunk_overlap))

    filter_doc_id: str | list[str] | None = None
    if doc_id:
        parts = [s.strip() for s in doc_id.split(",") if s.strip()]
        filter_doc_id = parts if len(parts) > 1 else parts[0] if parts else None
    chunks = build_chunk_list(docs_file, chunk_fn, doc_id=filter_doc_id, limit=limit)
    stats = compute_chunk_stats(chunks)

    config_info = {
        "strategy": cfg.chunking.strategy,
        "chunk_size": cfg.chunking.chunk_size,
        "chunk_overlap": cfg.chunking.chunk_overlap,
    }

    if output:
        output.parent.mkdir(parents=True, exist_ok=True)
        if output.suffix == ".html":
            report = generate_html_report(chunks, stats, config_info)
        else:
            report = generate_markdown_report(chunks, stats, config_info)
        output.write_text(report, encoding="utf-8")
        console.print(f"[green]OK[/green] Report exported -> {output}")
    else:
        # Terminal output with rich
        from rich.table import Table

        console.print(f"\n[bold]Chunk Preview[/bold] (config: {config})\n")

        stats_table = Table(title="Statistics")
        stats_table.add_column("Metric", style="cyan")
        stats_table.add_column("Value", justify="right")
        for key in ["total_chunks", "total_docs", "min_length", "max_length", "avg_length"]:
            stats_table.add_row(key, str(stats.get(key, "")))
        console.print(stats_table)

        console.print(
            f"\n[bold]Config:[/bold] strategy={cfg.chunking.strategy}, "
            f"chunk_size={cfg.chunking.chunk_size}, overlap={cfg.chunking.chunk_overlap}\n"
        )

        display_chunks = chunks[:20] if not limit else chunks
        for chunk in display_chunks:
            title = chunk.get("metadata", {}).get("title", chunk["doc_id"])
            header = (
                f"Chunk {chunk['id']} | doc: {chunk['doc_id']} | "
                f"title: {title} | {len(chunk['text'])} chars"
            )
            console.print(Panel(chunk["text"][:500], title=header, border_style="dim"))

        if len(chunks) > len(display_chunks):
            console.print(
                f"\n[dim]... and {len(chunks) - len(display_chunks)} more chunks "
                f"(use --limit or --output to see all)[/dim]"
            )


@app.command("ask-debug")
def ask_debug(
    question: str = typer.Argument(..., help="问题"),
    config: Path = typer.Option(
        Path("configs/baseline.yaml"),
        "--config",
        "-c",
        help="配置文件路径",
    ),
    index_dir: Path = typer.Option(
        Path("data/index"),
        "--index",
        "-i",
        help="索引目录",
    ),
):
    """问答调试：检索 + 生成，自动输出详细 Markdown 报告到 results/ask/"""
    import re
    from datetime import datetime

    from raglab.generation.answer import AnswerGenerator
    from raglab.generation.llm import create_llm_client
    from raglab.settings import PipelineConfig

    cfg = PipelineConfig.from_yaml(config)
    retriever = _build_retriever(cfg, index_dir)
    enhancer = _create_enhancer(cfg)
    llm_client = create_llm_client()
    generator = AnswerGenerator(llm_client)

    console.print("[dim]Searching...[/dim]")
    results = _retrieve_with_qe(question, retriever, cfg, enhancer)

    console.print("[dim]Generating...[/dim]")
    answer_result = generator.generate(question, results[:5])

    console.print(Panel(answer_result["answer"], title="回答", border_style="green"))
    if answer_result["citations"]:
        console.print(f"\n[dim]Citations: {answer_result['citations']}[/dim]")

    now = datetime.now()
    timestamp = now.strftime("%Y%m%d_%H%M%S")
    slug = re.sub(r"[^\w\u4e00-\u9fff]+", "_", question).strip("_")[:30]

    lines: list[str] = []
    lines.append("# Ask Debug Report\n")

    # Query section
    lines.append("## Query\n")
    lines.append(f"- **Question**: {question}")
    lines.append(f"- **Timestamp**: {now.strftime('%Y-%m-%d %H:%M:%S')}\n")

    # Pipeline config section
    lines.append("## Pipeline Config\n")
    lines.append("| Parameter | Value |")
    lines.append("| --- | --- |")
    lines.append(f"| config_file | {config} |")
    lines.append(f"| retrieval_mode | {cfg.retrieval.mode} |")
    lines.append(f"| dense_top_k | {cfg.retrieval.dense_top_k} |")
    lines.append(f"| sparse_top_k | {cfg.retrieval.sparse_top_k} |")
    lines.append(f"| rrf_k | {cfg.retrieval.rrf_k} |")
    lines.append(f"| use_rerank | {cfg.retrieval.use_rerank} |")
    lines.append(f"| query_enhance_strategy | {cfg.query_enhance.strategy} |")
    lines.append(f"| query_enhance_num_variants | {cfg.query_enhance.num_variants} |")
    lines.append(f"| query_enhance_rrf_k | {cfg.query_enhance.qe_rrf_k} |")
    lines.append(f"| chunking_strategy | {cfg.chunking.strategy} |")
    lines.append(f"| chunk_size | {cfg.chunking.chunk_size} |")
    lines.append(f"| chunk_overlap | {cfg.chunking.chunk_overlap} |")
    lines.append(f"| refusal_enabled | {cfg.refusal.enabled} |")
    lines.append(f"| refusal_strategy | {cfg.refusal.strategy} |")
    lines.append(f"| refusal_threshold | {cfg.refusal.threshold} |\n")

    # Retrieved chunks section
    lines.append(f"## Retrieved Chunks ({len(results)} results)\n")
    for i, r in enumerate(results):
        doc_id = r.get("doc_id", r.get("id", "unknown"))
        chunk_id = r.get("chunk_id", "N/A")
        score = r.get("score", 0.0)
        rrf_score = r.get("rrf_score")
        text = r.get("text", "")
        metadata = r.get("metadata", {})
        title = metadata.get("title", "") if isinstance(metadata, dict) else ""

        score_label = f"score: {score:.4f}"
        if rrf_score is not None:
            score_label += f" | rrf_score: {rrf_score:.4f}"

        lines.append(f"### #{i + 1} — {score_label}\n")
        lines.append(f"- **doc_id**: {doc_id}")
        lines.append(f"- **chunk_id**: {chunk_id}")
        if title:
            lines.append(f"- **title**: {title}")
        lines.append(f"- **length**: {len(text)} chars\n")
        lines.append("```")
        lines.append(text)
        lines.append("```\n")

    # Generated answer section
    lines.append("## Generated Answer\n")
    lines.append(answer_result["answer"])
    lines.append("")

    # Citations section
    if answer_result["citations"]:
        lines.append("## Citations\n")
        for idx in answer_result["citations"]:
            if idx - 1 < len(results):
                r = results[idx - 1]
                doc_id = r.get("doc_id", r.get("id", "unknown"))
                lines.append(f"- [{idx}] {doc_id}")
        lines.append("")

    # --- write file ---
    output_dir = Path("results/ask")
    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = output_dir / f"{timestamp}_{slug}.md"
    output_file.write_text("\n".join(lines), encoding="utf-8")
    console.print(f"\n[green]OK[/green] Debug report saved -> {output_file}")


if __name__ == "__main__":
    app()
