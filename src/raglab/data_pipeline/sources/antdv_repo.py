"""扫描 ant-design-vue repo 的中文文档"""

from __future__ import annotations

from pathlib import Path
from typing import Iterator


def scan_zh_cn_files(root: Path) -> Iterator[Path]:
    """
    扫描目录下所有 .zh-CN.md 文件。

    Args:
        root: 根目录路径

    Yields:
        符合条件的文件路径
    """
    yield from root.glob("**/*.zh-CN.md")


def extract_component_info(path: Path) -> dict[str, str]:
    """
    从文件路径提取组件信息。

    例如: components/button/index.zh-CN.md
    返回: {"component": "button", "category": "components"}
    """
    parts = path.parts
    info = {"component": "", "category": ""}

    for i, part in enumerate(parts):
        if part in ("components", "docs"):
            info["category"] = part
            if i + 1 < len(parts) and not parts[i + 1].endswith(".md"):
                info["component"] = parts[i + 1]
            break

    return info
