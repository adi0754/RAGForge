"""Chunk preview: statistics and report generation."""

from __future__ import annotations

import html as html_module
import json
from pathlib import Path
from typing import Callable


def compute_chunk_stats(chunks: list[dict]) -> dict:
    """Compute statistics for a list of chunk dicts.

    Args:
        chunks: List of {"id", "doc_id", "text", "metadata"} dicts.

    Returns:
        Dict with total_chunks, total_docs, min/max/avg_length,
        length_distribution (histogram buckets).
    """
    if not chunks:
        return {
            "total_chunks": 0,
            "total_docs": 0,
            "min_length": 0,
            "max_length": 0,
            "avg_length": 0.0,
            "length_distribution": {},
        }

    lengths = [len(c["text"]) for c in chunks]
    doc_ids = {c["doc_id"] for c in chunks}

    # Build histogram: buckets of 100 chars
    buckets: dict[str, int] = {}
    for length in lengths:
        bucket = (length // 100) * 100
        label = f"{bucket}-{bucket + 99}"
        buckets[label] = buckets.get(label, 0) + 1

    return {
        "total_chunks": len(chunks),
        "total_docs": len(doc_ids),
        "min_length": min(lengths),
        "max_length": max(lengths),
        "avg_length": round(sum(lengths) / len(lengths), 1),
        "length_distribution": buckets,
    }


def build_chunk_list(
    docs_file: Path,
    chunk_fn: Callable[[str], list[str]],
    doc_id: str | list[str] | None = None,
    limit: int = 0,
) -> list[dict]:
    """Read docs.jsonl, apply chunk_fn, return list of chunk dicts.

    Args:
        docs_file: Path to docs.jsonl.
        chunk_fn: Function that splits text into chunks.
        doc_id: If set, only process documents with these IDs.
            Accepts a single string, a list of strings, or None.
        limit: Max number of chunks to return (0 = unlimited).

    Returns:
        List of {"id", "doc_id", "text", "metadata"} dicts.
    """
    # Normalize doc_id filter to a set for O(1) lookup
    if isinstance(doc_id, str):
        filter_ids: set[str] | None = {doc_id}
    elif isinstance(doc_id, list):
        filter_ids = set(doc_id) if doc_id else None
    else:
        filter_ids = None

    chunks: list[dict] = []
    chunk_id = 0

    with open(docs_file, encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            doc = json.loads(line)
            if filter_ids and doc.get("id") not in filter_ids:
                continue
            for chunk_text in chunk_fn(doc.get("text", "")):
                chunks.append(
                    {
                        "id": str(chunk_id),
                        "doc_id": doc.get("id", ""),
                        "text": chunk_text,
                        "metadata": doc.get("metadata", {}),
                    }
                )
                chunk_id += 1
                if limit and chunk_id >= limit:
                    return chunks

    return chunks


def generate_markdown_report(
    chunks: list[dict],
    stats: dict,
    config_info: dict,
) -> str:
    """Generate a Markdown report of chunk preview.

    Args:
        chunks: List of chunk dicts.
        stats: Output of compute_chunk_stats().
        config_info: Dict with strategy, chunk_size, chunk_overlap.

    Returns:
        Markdown string.
    """
    lines: list[str] = []
    lines.append("# Chunk Preview Report\n")

    # Config section
    lines.append("## Configuration\n")
    lines.append("| Parameter | Value |")
    lines.append("|---|---|")
    for key, value in config_info.items():
        lines.append(f"| {key} | {value} |")
    lines.append("")

    # Stats section
    lines.append("## Statistics\n")
    lines.append("| Metric | Value |")
    lines.append("|---|---:|")
    for key in ["total_chunks", "total_docs", "min_length", "max_length", "avg_length"]:
        lines.append(f"| {key} | {stats.get(key, '')} |")
    lines.append("")

    # Distribution
    dist = stats.get("length_distribution", {})
    if dist:
        lines.append("## Length Distribution\n")
        lines.append("| Range (chars) | Count |")
        lines.append("|---|---:|")
        for bucket, count in sorted(dist.items(), key=lambda x: int(x[0].split("-")[0])):
            lines.append(f"| {bucket} | {count} |")
        lines.append("")

    # Chunks
    lines.append("## Chunks\n")
    for chunk in chunks:
        title = chunk.get("metadata", {}).get("title", chunk["doc_id"])
        lines.append(f"### Chunk {chunk['id']} (doc: {chunk['doc_id']}, title: {title})\n")
        lines.append(f"**Length:** {len(chunk['text'])} chars\n")
        lines.append("```")
        lines.append(chunk["text"][:2000])  # Truncate very long chunks for readability
        lines.append("```\n")

    return "\n".join(lines)


def generate_html_report(
    chunks: list[dict],
    stats: dict,
    config_info: dict,
) -> str:
    """Generate an HTML report with collapsible chunk panels.

    Args:
        chunks: List of chunk dicts.
        stats: Output of compute_chunk_stats().
        config_info: Dict with strategy, chunk_size, chunk_overlap.

    Returns:
        Complete HTML document string.
    """
    config_rows = "".join(f"<tr><td>{k}</td><td>{v}</td></tr>" for k, v in config_info.items())
    stats_rows = "".join(
        f"<tr><td>{k}</td><td>{stats.get(k, '')}</td></tr>"
        for k in ["total_chunks", "total_docs", "min_length", "max_length", "avg_length"]
    )

    dist = stats.get("length_distribution", {})
    dist_rows = "".join(
        f"<tr><td>{bucket}</td><td>{count}</td></tr>"
        for bucket, count in sorted(dist.items(), key=lambda x: int(x[0].split("-")[0]))
    )

    chunk_sections = []
    for chunk in chunks:
        title = chunk.get("metadata", {}).get("title", chunk["doc_id"])
        escaped_text = html_module.escape(chunk["text"][:2000])
        chunk_sections.append(
            f'<details class="chunk">'
            f"<summary>Chunk {chunk['id']} | doc: {chunk['doc_id']} | "
            f"title: {html_module.escape(str(title))} | "
            f"{len(chunk['text'])} chars</summary>"
            f"<pre>{escaped_text}</pre>"
            f"</details>"
        )

    chunks_html = "\n".join(chunk_sections)

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<title>Chunk Preview Report</title>
<style>
  body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
         max-width: 960px; margin: 0 auto; padding: 20px; background: #fafafa; }}
  h1 {{ color: #1a1a1a; border-bottom: 2px solid #e0e0e0; padding-bottom: 8px; }}
  h2 {{ color: #333; margin-top: 24px; }}
  table {{ border-collapse: collapse; width: 100%; margin: 12px 0; }}
  th, td {{ border: 1px solid #ddd; padding: 8px 12px; text-align: left; }}
  th {{ background: #f5f5f5; }}
  tr:nth-child(even) {{ background: #fafafa; }}
  details.chunk {{ margin: 8px 0; border: 1px solid #e0e0e0; border-radius: 4px;
                   background: #fff; }}
  details.chunk summary {{ padding: 10px 14px; cursor: pointer; font-weight: 500;
                           background: #f9f9f9; border-radius: 4px; }}
  details.chunk summary:hover {{ background: #f0f0f0; }}
  details.chunk pre {{ padding: 12px 14px; margin: 0; white-space: pre-wrap;
                       word-break: break-all; font-size: 13px; background: #fdfdfd;
                       border-top: 1px solid #eee; max-height: 400px; overflow-y: auto; }}
</style>
</head>
<body>
<h1>Chunk Preview Report</h1>

<h2>Configuration</h2>
<table><tr><th>Parameter</th><th>Value</th></tr>{config_rows}</table>

<h2>Statistics</h2>
<table><tr><th>Metric</th><th>Value</th></tr>{stats_rows}</table>

<h2>Length Distribution</h2>
<table><tr><th>Range (chars)</th><th>Count</th></tr>{dist_rows}</table>

<h2>Chunks ({stats.get("total_chunks", 0)})</h2>
{chunks_html}

</body>
</html>"""
