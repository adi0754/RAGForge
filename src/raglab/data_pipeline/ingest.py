"""数据处理主入口"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Iterator

from .normalize import normalize_document
from .parsers.markdown_parser import parse_markdown
from .sources.antdv_repo import extract_component_info, scan_zh_cn_files


def ingest_documents(source_dir: Path, output_file: Path) -> int:
    """
    从源目录读取 Markdown 文件，处理后输出 JSONL。

    Args:
        source_dir: 源文件目录
        output_file: 输出 JSONL 文件路径

    Returns:
        处理的文档数量
    """
    output_file.parent.mkdir(parents=True, exist_ok=True)

    count = 0
    with open(output_file, "w", encoding="utf-8") as f:
        for doc in _process_documents(source_dir):
            f.write(json.dumps(doc, ensure_ascii=False) + "\n")
            count += 1

    return count


def _process_documents(source_dir: Path) -> Iterator[dict]:
    for file_path in scan_zh_cn_files(source_dir):
        content = file_path.read_text(encoding="utf-8")
        parsed = parse_markdown(content)

        path_info = extract_component_info(file_path)
        parsed["metadata"].update(path_info)

        try:
            rel_path = file_path.relative_to(source_dir)
        except ValueError:
            rel_path = file_path

        yield normalize_document(
            path=rel_path,
            title=parsed["title"],
            text=parsed["text"],
            metadata=parsed["metadata"],
            source="repo",
        )
