"""Chunking 策略实现"""

from __future__ import annotations

import re
from typing import Iterator


def chunk_fixed_size(
    text: str,
    chunk_size: int = 512,
    overlap: int = 64,
) -> Iterator[str]:
    """
    按固定大小切分文本。

    Args:
        text: 输入文本
        chunk_size: 每个 chunk 的最大字符数
        overlap: chunk 之间的重叠字符数

    Yields:
        切分后的文本块
    """
    if not text:
        return

    if chunk_size <= 0:
        return

    overlap = max(0, min(overlap, chunk_size))

    start = 0
    while start < len(text):
        end = start + chunk_size
        yield text[start:end]

        start = end - overlap
        if start >= len(text):
            break


def chunk_header_aware(
    text: str,
    chunk_size: int = 512,
    overlap: int = 64,
) -> Iterator[str]:
    """
    按 Markdown 标题切分，保留层级上下文。

    策略:
    1. 先按标题切分成 sections
    2. 每个 section 如果超过 chunk_size，再用 fixed_size 切分
    3. 每个 chunk 前缀加上标题层级路径

    Yields:
        带有标题上下文的文本块
    """
    if not text:
        return

    if chunk_size <= 0:
        return

    sections = _parse_sections(text)

    for section in sections:
        header_prefix = section["header_path"]
        content = section["content"]

        prefix = f"[{header_prefix}]\n\n" if header_prefix else ""

        if len(prefix) + len(content) <= chunk_size:
            yield prefix + content
            continue

        available_size = max(1, chunk_size - len(prefix))
        for sub_chunk in chunk_fixed_size(content, available_size, overlap):
            yield prefix + sub_chunk


def _parse_sections(text: str) -> list[dict[str, str]]:
    """
    解析 Markdown 文本的标题结构。

    Returns:
        [{"header_path": "Title > Section", "content": "..."}]
    """
    header_pattern = re.compile(r"^(#{1,6})\s+(.+)$", re.MULTILINE)

    sections: list[dict[str, str]] = []
    header_stack: list[tuple[int, str]] = []

    last_end = 0

    for match in header_pattern.finditer(text):
        if last_end < match.start():
            content = text[last_end : match.start()].strip()
            if content:
                header_path = " > ".join(h[1] for h in header_stack)
                sections.append({"header_path": header_path, "content": content})

        level = len(match.group(1))
        title = match.group(2).strip()

        while header_stack and header_stack[-1][0] >= level:
            header_stack.pop()

        header_stack.append((level, title))
        last_end = match.end()

    if last_end < len(text):
        content = text[last_end:].strip()
        if content:
            header_path = " > ".join(h[1] for h in header_stack)
            sections.append({"header_path": header_path, "content": content})

    if not sections and text.strip():
        sections.append({"header_path": "", "content": text.strip()})

    return sections
