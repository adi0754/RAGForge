"""统一配置加载（从 .env + yaml）"""

from __future__ import annotations

from dataclasses import dataclass, field, fields
from pathlib import Path
from typing import ClassVar, Literal, TypeVar

import yaml
from dotenv import find_dotenv, load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict

load_dotenv(find_dotenv(), override=False)


class LLMSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="LLM_", extra="ignore")

    base_url: str = "https://api.openai.com/v1"
    api_key: str = ""
    model: str = "gpt-4o-mini"
    temperature: float = 0.0
    max_tokens: int = 1024
    timeout: float = 120.0
    max_retries: int = 8


class EmbedSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="EMBED_", extra="ignore")

    api_type: Literal["openai", "modelscope"] = "openai"
    base_url: str = "https://api.openai.com/v1"
    api_key: str = ""
    model: str = "text-embedding-3-small"
    dimension: int = 1536
    batch_size: int = 32
    timeout: float = 60.0
    max_retries: int = 8


class RerankSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="RERANK_", extra="ignore")

    base_url: str = "https://api.jina.ai/v1"
    api_key: str = ""
    model: str = "jina-reranker-v2-base-multilingual"
    top_n: int = 5
    timeout: float = 60.0
    max_retries: int = 5


@dataclass
class ChunkingConfig:
    strategy: str = "fixed_size"
    chunk_size: int = 512
    chunk_overlap: int = 64
    _VALID_STRATEGIES: ClassVar[tuple[str, str]] = ("fixed_size", "header_aware")

    def __post_init__(self) -> None:
        if self.strategy not in self._VALID_STRATEGIES:
            raise ValueError(
                f"chunking.strategy must be one of {self._VALID_STRATEGIES}, got '{self.strategy}'"
            )


@dataclass
class RetrievalConfig:
    mode: str = "dense"
    dense_top_k: int = 20
    sparse_top_k: int = 20
    rrf_k: int = 60
    use_rerank: bool = False
    gated_rerank: bool = False
    _VALID_MODES: ClassVar[tuple[str, str, str]] = ("dense", "sparse", "hybrid")

    def __post_init__(self) -> None:
        if self.mode not in self._VALID_MODES:
            raise ValueError(
                f"retrieval.mode must be one of {self._VALID_MODES}, got '{self.mode}'"
            )


@dataclass
class RefusalConfig:
    enabled: bool = False
    strategy: str = "threshold"
    threshold: float = 0.3
    margin: float = 0.1
    _VALID_STRATEGIES: ClassVar[tuple[str, str]] = ("threshold", "margin")

    def __post_init__(self) -> None:
        if self.strategy not in self._VALID_STRATEGIES:
            raise ValueError(
                f"refusal.strategy must be one of {self._VALID_STRATEGIES}, got '{self.strategy}'"
            )


@dataclass
class QueryEnhanceConfig:
    """Query Enhancement 配置。"""

    strategy: str = "none"
    num_variants: int = 3
    qe_rrf_k: int = 60
    _VALID_STRATEGIES: ClassVar[tuple[str, ...]] = ("none", "expansion", "self_query", "hyde")

    def __post_init__(self) -> None:
        if self.strategy not in self._VALID_STRATEGIES:
            raise ValueError(
                "query_enhance.strategy must be one of "
                f"{self._VALID_STRATEGIES}, got '{self.strategy}'"
            )


@dataclass
class PipelineConfig:
    """从 YAML 加载的完整配置"""

    chunking: ChunkingConfig = field(default_factory=ChunkingConfig)
    retrieval: RetrievalConfig = field(default_factory=RetrievalConfig)
    refusal: RefusalConfig = field(default_factory=RefusalConfig)
    query_enhance: QueryEnhanceConfig = field(default_factory=QueryEnhanceConfig)

    @classmethod
    def from_yaml(cls, path: Path) -> "PipelineConfig":
        with open(path, encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}

        chunking = _build_config(ChunkingConfig, data.get("chunking") or {}, "chunking")
        retrieval = _build_config(RetrievalConfig, data.get("retrieval") or {}, "retrieval")
        refusal = _build_config(RefusalConfig, data.get("refusal") or {}, "refusal")
        query_enhance = _build_config(
            QueryEnhanceConfig,
            data.get("query_enhance") or {},
            "query_enhance",
        )
        return cls(
            chunking=chunking,
            retrieval=retrieval,
            refusal=refusal,
            query_enhance=query_enhance,
        )


ConfigType = TypeVar("ConfigType")


def _build_config(config_cls: type[ConfigType], raw: dict, section: str) -> ConfigType:
    """从 dict 构建 dataclass，校验无多余 key。"""
    if not isinstance(raw, dict):
        raise ValueError(f"{section} must be a mapping, got {type(raw).__name__}")

    valid_keys = {item.name for item in fields(config_cls)}
    unknown_keys = set(raw.keys()) - valid_keys
    if unknown_keys:
        raise ValueError(
            f"{section} contains unknown keys: {unknown_keys}. Valid keys: {valid_keys}"
        )

    return config_cls(**{key: value for key, value in raw.items() if key in valid_keys})


llm_settings = LLMSettings()
embed_settings = EmbedSettings()
rerank_settings = RerankSettings()
