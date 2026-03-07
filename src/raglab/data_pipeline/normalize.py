"""文档标准化"""

from __future__ import annotations

from pathlib import Path
from typing import Any


def normalize_document(
    path: Path,
    title: str,
    text: str,
    metadata: dict[str, Any],
    source: str = "repo",
) -> dict[str, Any]:
    """
    将解析后的文档标准化为统一格式。

    Returns:
        {
            "id": str,
            "text": str,
            "metadata": {...}
        }
    """
    component = metadata.get("component", "")
    if component:
        doc_id = f"{component}-zh-CN"
    else:
        doc_id = path.stem.replace(".", "-")

    return {
        "id": doc_id,
        "text": text,
        "metadata": {
            "source": source,
            "path": str(path),
            "title": title,
            "category": metadata.get("category", ""),
            "type": metadata.get("type", ""),
            "component": component,
            "lang": "zh-CN",
        },
    }
