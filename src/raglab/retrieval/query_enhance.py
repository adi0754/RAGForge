"""Query Enhancement（查询增强）模块。"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)

EXPANSION_PROMPT_VERSION = "qe-expansion-v1"
SELF_QUERY_PROMPT_VERSION = "qe-self-query-v1"
HYDE_PROMPT_VERSION = "qe-hyde-v1"

_PROMPT_VERSIONS = {
    "expansion": EXPANSION_PROMPT_VERSION,
    "self_query": SELF_QUERY_PROMPT_VERSION,
    "hyde": HYDE_PROMPT_VERSION,
}


@dataclass
class QueryEnhanceResult:
    """查询增强结果。"""

    queries: list[str]
    component_filter: list[str] = field(default_factory=list)
    filter_mode: str = "none"
    hyde_query: str = ""
    used_fallback: bool = False


class QueryEnhancer:
    """查询增强器。"""

    def __init__(
        self,
        strategy: str = "none",
        llm_client: object | None = None,
        num_variants: int = 3,
        known_components: set[str] | None = None,
    ):
        self.strategy = strategy
        self.llm_client = llm_client
        self.num_variants = num_variants
        self.known_components = {component.lower() for component in known_components or set()}
        self.prompt_version = _PROMPT_VERSIONS.get(strategy, "")

    def enhance(self, query: str) -> QueryEnhanceResult:
        """增强查询。"""
        if self.strategy == "none":
            return QueryEnhanceResult(queries=[query])

        if self.strategy == "self_query":
            return self._self_query(query)

        if self.llm_client is None:
            raise ValueError(f"strategy='{self.strategy}' requires llm_client, but got None")

        try:
            if self.strategy == "expansion":
                return self._expand(query)
            if self.strategy == "hyde":
                return self._hyde(query)
        except Exception:
            logger.warning(
                "Query enhancement failed for strategy='%s', fallback to original query",
                self.strategy,
            )
            return QueryEnhanceResult(queries=[query], used_fallback=True)

        return QueryEnhanceResult(queries=[query], used_fallback=True)

    def _expand(self, query: str) -> QueryEnhanceResult:
        """生成多个语义等价查询。"""
        prompt = (
            f"请将以下问题改写成 {self.num_variants} 个不同的表达方式，"
            "保持意思相同但用词不同。每行输出一个改写结果，不要序号，不要其他解释。\n\n"
            f"原问题：{query}"
        )
        response = self.llm_client.generate(prompt)
        variants = [line.strip() for line in response.splitlines() if line.strip()]
        variants = variants[: self.num_variants]

        seen = {query.strip().lower()}
        unique_variants: list[str] = []
        for variant in variants:
            dedup_key = variant.strip().lower()
            if dedup_key in seen:
                continue
            seen.add(dedup_key)
            unique_variants.append(variant)

        return QueryEnhanceResult(queries=[query, *unique_variants])

    def _self_query(self, query: str) -> QueryEnhanceResult:
        """提取组件名用于检索过滤。"""
        matched = self._match_known_components(query)
        if matched:
            filter_mode = "or" if len(matched) > 1 else "hard"
            return QueryEnhanceResult(
                queries=[query],
                component_filter=matched,
                filter_mode=filter_mode,
            )

        if self.llm_client is None:
            return QueryEnhanceResult(queries=[query])

        try:
            prompt = (
                "从以下问题中提取 Ant Design Vue 组件名称。\n"
                "如果问题提到了某个具体组件，返回该组件的英文名（小写连字符格式，如 button, date-picker）。\n"
                "如果没有提到具体组件，返回空字符串。只返回组件名，不要其他内容。\n\n"
                f"问题：{query}"
            )
            response = self.llm_client.generate(prompt)
            response_text = response if isinstance(response, str) else ""
            component = _normalize_component_name(response_text.strip())
        except Exception:
            logger.warning("Self-query LLM failed, skip component filter")
            return QueryEnhanceResult(queries=[query], used_fallback=True)

        if not component:
            return QueryEnhanceResult(queries=[query])
        if self.known_components and component not in self.known_components:
            logger.warning(
                "Self-query extracted unknown component '%s', skip component filter",
                component,
            )
            return QueryEnhanceResult(queries=[query])

        return QueryEnhanceResult(
            queries=[query],
            component_filter=[component],
            filter_mode="hard",
        )

    def _hyde(self, query: str) -> QueryEnhanceResult:
        """生成假设性文档。"""
        prompt = (
            "请根据以下问题，写一段假设性的文档内容作为答案。\n"
            "内容应该像是从 Ant Design Vue 官方文档中摘录的一段文字。\n"
            "不需要完全准确，但要包含可能出现在真实文档中的关键词和术语。\n"
            "直接输出文档内容，不要加任何前缀或解释。\n\n"
            f"问题：{query}"
        )
        response = self.llm_client.generate(prompt).strip()
        return QueryEnhanceResult(queries=[query], hyde_query=response)

    def _match_known_components(self, query: str) -> list[str]:
        """规则匹配组件名，长名称优先。"""
        if not self.known_components:
            return []

        query_lower = query.lower()
        matched: list[tuple[int, str]] = []
        for component in sorted(self.known_components, key=len, reverse=True):
            forms = (component, component.replace("-", ""))
            for form in forms:
                pos = query_lower.find(form)
                if pos < 0:
                    continue
                if not _is_boundary(query_lower, pos, len(form)):
                    continue
                matched.append((pos, component))
                break

        matched.sort(key=lambda item: item[0])

        seen: set[str] = set()
        ordered_components: list[str] = []
        for _, component in matched:
            if component in seen:
                continue
            seen.add(component)
            ordered_components.append(component)
        return ordered_components


def apply_component_filter(
    results: list[dict],
    component_filter: list[str],
    filter_mode: str = "hard",
    min_coverage: int = 1,
) -> list[dict]:
    """按组件名过滤检索结果。"""
    if not component_filter:
        return results

    normalized_filter = {component.lower() for component in component_filter}

    def get_component(result: dict) -> str:
        metadata = result.get("metadata", {})
        if not isinstance(metadata, dict):
            return ""
        return str(metadata.get("component", "")).lower()

    if filter_mode == "hard":
        target = component_filter[0].lower()
        filtered = [result for result in results if get_component(result) == target]
    else:
        filtered = [result for result in results if get_component(result) in normalized_filter]
        covered = {get_component(result) for result in filtered} & normalized_filter
        if len(covered) < min_coverage:
            return results

    return filtered or results


def _normalize_component_name(value: str) -> str:
    """将 LLM 输出规整为组件名格式。"""
    return "".join(char for char in value.lower() if char.isalnum() or char == "-").strip("-")


def _is_boundary(text: str, start: int, length: int) -> bool:
    """仅把 ASCII 单词字符视为需要连续匹配的边界。"""
    before_ok = start == 0 or not _is_ascii_word_char(text[start - 1])
    end = start + length
    after_ok = end >= len(text) or not _is_ascii_word_char(text[end])
    return before_ok and after_ok


def _is_ascii_word_char(value: str) -> bool:
    """判断是否为 ASCII 单词字符。"""
    return value.isascii() and value.isalnum()
