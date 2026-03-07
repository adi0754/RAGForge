"""Markdown 文件解析器"""

from __future__ import annotations

import re
from typing import Any

import yaml


_FRONTMATTER_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n", re.DOTALL)
_H1_RE = re.compile(r"^#\s+(.+)$", re.MULTILINE)


def parse_markdown(content: str) -> dict[str, Any]:
    """
    解析 Markdown 内容，提取 frontmatter 和正文。

    Returns:
        {
            "title": str,
            "text": str,  # 纯文本，去除 frontmatter
            "metadata": dict  # frontmatter 中的元数据
        }
    """
    metadata: dict[str, Any] = {}
    text = content
    title = ""

    frontmatter_match = _FRONTMATTER_RE.match(content)
    if frontmatter_match:
        frontmatter_text = frontmatter_match.group(1)
        text = content[frontmatter_match.end() :]

        try:
            loaded = yaml.safe_load(frontmatter_text) or {}
        except yaml.YAMLError:
            loaded = {}

        if isinstance(loaded, dict):
            metadata.update(loaded)
            if isinstance(metadata.get("title"), str):
                title = metadata["title"].strip()

    if not title:
        title_match = _H1_RE.search(text)
        if title_match:
            title = title_match.group(1).strip()

    return {
        "title": title,
        "text": text.strip(),
        "metadata": metadata,
    }
