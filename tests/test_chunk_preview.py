from raglab.demo.cli import app
from raglab.indexing.chunk_preview import (
    build_chunk_list,
    compute_chunk_stats,
    generate_html_report,
    generate_markdown_report,
)
from raglab.indexing.chunking import chunk_fixed_size
from typer.testing import CliRunner


def test_compute_chunk_stats_basic():
    chunks = [
        {"id": "0", "doc_id": "doc-a", "text": "Hello world", "metadata": {}},
        {"id": "1", "doc_id": "doc-a", "text": "A" * 200, "metadata": {}},
        {"id": "2", "doc_id": "doc-b", "text": "Short", "metadata": {}},
    ]
    stats = compute_chunk_stats(chunks)
    assert stats["total_chunks"] == 3
    assert stats["total_docs"] == 2
    assert stats["min_length"] == len("Short")
    assert stats["max_length"] == 200
    assert isinstance(stats["avg_length"], float)
    assert "length_distribution" in stats


def test_build_chunk_list_from_jsonl(tmp_path):
    docs_file = tmp_path / "docs.jsonl"
    docs_file.write_text(
        '{"id": "doc-a", "text": "Hello world! " , "metadata": {"title": "A"}}\n'
        '{"id": "doc-b", "text": "' + "X" * 600 + '", "metadata": {"title": "B"}}\n',
        encoding="utf-8",
    )

    def chunk_fn(text: str) -> list[str]:
        return list(chunk_fixed_size(text, chunk_size=512, overlap=64))

    chunks = build_chunk_list(docs_file, chunk_fn)
    assert len(chunks) >= 2  # doc-a: 1 chunk, doc-b: 2 chunks
    assert all("doc_id" in c for c in chunks)
    assert all("text" in c for c in chunks)


def test_build_chunk_list_filter_doc_id(tmp_path):
    docs_file = tmp_path / "docs.jsonl"
    docs_file.write_text(
        '{"id": "doc-a", "text": "AAA", "metadata": {}}\n'
        '{"id": "doc-b", "text": "BBB", "metadata": {}}\n',
        encoding="utf-8",
    )

    def chunk_fn(text: str) -> list[str]:
        return [text]

    chunks = build_chunk_list(docs_file, chunk_fn, doc_id="doc-a")
    assert len(chunks) == 1
    assert chunks[0]["doc_id"] == "doc-a"


def test_build_chunk_list_filter_multiple_doc_ids(tmp_path):
    docs_file = tmp_path / "docs.jsonl"
    docs_file.write_text(
        '{"id": "doc-a", "text": "AAA", "metadata": {}}\n'
        '{"id": "doc-b", "text": "BBB", "metadata": {}}\n'
        '{"id": "doc-c", "text": "CCC", "metadata": {}}\n',
        encoding="utf-8",
    )

    def chunk_fn(text: str) -> list[str]:
        return [text]

    # Filter by list of doc IDs
    chunks = build_chunk_list(docs_file, chunk_fn, doc_id=["doc-a", "doc-c"])
    assert len(chunks) == 2
    doc_ids = {c["doc_id"] for c in chunks}
    assert doc_ids == {"doc-a", "doc-c"}


def test_generate_markdown_report():
    chunks = [
        {"id": "0", "doc_id": "doc-a", "text": "Hello world", "metadata": {"title": "A"}},
        {"id": "1", "doc_id": "doc-a", "text": "Second chunk", "metadata": {"title": "A"}},
    ]
    stats = {
        "total_chunks": 2,
        "total_docs": 1,
        "min_length": 11,
        "max_length": 12,
        "avg_length": 11.5,
        "length_distribution": {"0-99": 2},
    }
    config_info = {"strategy": "fixed_size", "chunk_size": 512, "chunk_overlap": 64}

    md = generate_markdown_report(chunks, stats, config_info)
    assert "# Chunk Preview Report" in md
    assert "total_chunks" in md or "2" in md
    assert "Hello world" in md
    assert "fixed_size" in md


def test_generate_html_report():
    chunks = [
        {"id": "0", "doc_id": "doc-a", "text": "Hello world", "metadata": {"title": "A"}},
        {"id": "1", "doc_id": "doc-a", "text": "Second chunk", "metadata": {"title": "A"}},
    ]
    stats = {
        "total_chunks": 2,
        "total_docs": 1,
        "min_length": 11,
        "max_length": 12,
        "avg_length": 11.5,
        "length_distribution": {"0-99": 2},
    }
    config_info = {"strategy": "fixed_size", "chunk_size": 512, "chunk_overlap": 64}

    html = generate_html_report(chunks, stats, config_info)
    assert "<html" in html
    assert "<details" in html  # Collapsible chunks
    assert "Hello world" in html
    assert "fixed_size" in html
    assert "total_chunks" in html or "2" in html


# --- CLI tests ---

runner = CliRunner()


def test_preview_chunks_cli_terminal(tmp_path):
    """Test preview-chunks outputs to terminal."""
    docs_file = tmp_path / "docs.jsonl"
    docs_file.write_text(
        '{"id": "doc-a", "text": "Hello world content here.", "metadata": {"title": "A"}}\n',
        encoding="utf-8",
    )
    config_file = tmp_path / "config.yaml"
    config_file.write_text(
        "chunking:\n  strategy: fixed_size\n  chunk_size: 512\n  chunk_overlap: 64\n"
        "retrieval:\n  mode: dense\nrefusal:\n  enabled: false\n",
        encoding="utf-8",
    )
    result = runner.invoke(
        app,
        [
            "preview-chunks",
            "--config",
            str(config_file),
            "--docs",
            str(docs_file),
            "--limit",
            "5",
        ],
    )
    assert result.exit_code == 0
    assert "Hello world" in result.stdout or "Chunk" in result.stdout


def test_preview_chunks_cli_multi_doc_id(tmp_path):
    """Test preview-chunks with comma-separated --doc-id."""
    docs_file = tmp_path / "docs.jsonl"
    docs_file.write_text(
        '{"id": "doc-a", "text": "Content A", "metadata": {"title": "A"}}\n'
        '{"id": "doc-b", "text": "Content B", "metadata": {"title": "B"}}\n'
        '{"id": "doc-c", "text": "Content C", "metadata": {"title": "C"}}\n',
        encoding="utf-8",
    )
    config_file = tmp_path / "config.yaml"
    config_file.write_text(
        "chunking:\n  strategy: fixed_size\n  chunk_size: 512\n  chunk_overlap: 64\n"
        "retrieval:\n  mode: dense\nrefusal:\n  enabled: false\n",
        encoding="utf-8",
    )
    output_file = tmp_path / "report.md"
    result = runner.invoke(
        app,
        [
            "preview-chunks",
            "--config",
            str(config_file),
            "--docs",
            str(docs_file),
            "--doc-id",
            "doc-a,doc-c",
            "--output",
            str(output_file),
        ],
    )
    assert result.exit_code == 0
    content = output_file.read_text(encoding="utf-8")
    assert "Content A" in content
    assert "Content C" in content
    assert "Content B" not in content


def test_preview_chunks_cli_markdown_output(tmp_path):
    """Test preview-chunks exports Markdown report."""
    docs_file = tmp_path / "docs.jsonl"
    docs_file.write_text(
        '{"id": "doc-a", "text": "Hello world content.", "metadata": {"title": "A"}}\n',
        encoding="utf-8",
    )
    config_file = tmp_path / "config.yaml"
    config_file.write_text(
        "chunking:\n  strategy: fixed_size\n  chunk_size: 512\n  chunk_overlap: 64\n"
        "retrieval:\n  mode: dense\nrefusal:\n  enabled: false\n",
        encoding="utf-8",
    )
    output_file = tmp_path / "report.md"
    result = runner.invoke(
        app,
        [
            "preview-chunks",
            "--config",
            str(config_file),
            "--docs",
            str(docs_file),
            "--output",
            str(output_file),
        ],
    )
    assert result.exit_code == 0
    assert output_file.exists()
    content = output_file.read_text(encoding="utf-8")
    assert "# Chunk Preview Report" in content


def test_preview_chunks_cli_html_output(tmp_path):
    """Test preview-chunks exports HTML report."""
    docs_file = tmp_path / "docs.jsonl"
    docs_file.write_text(
        '{"id": "doc-a", "text": "Hello world content.", "metadata": {"title": "A"}}\n',
        encoding="utf-8",
    )
    config_file = tmp_path / "config.yaml"
    config_file.write_text(
        "chunking:\n  strategy: fixed_size\n  chunk_size: 512\n  chunk_overlap: 64\n"
        "retrieval:\n  mode: dense\nrefusal:\n  enabled: false\n",
        encoding="utf-8",
    )
    output_file = tmp_path / "report.html"
    result = runner.invoke(
        app,
        [
            "preview-chunks",
            "--config",
            str(config_file),
            "--docs",
            str(docs_file),
            "--output",
            str(output_file),
        ],
    )
    assert result.exit_code == 0
    assert output_file.exists()
    content = output_file.read_text(encoding="utf-8")
    assert "<html" in content
    assert "<details" in content
