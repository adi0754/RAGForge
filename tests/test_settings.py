from __future__ import annotations

import pytest

from raglab.settings import PipelineConfig


class TestPipelineConfigFromYaml:
    def test_load_valid_config(self, tmp_path):
        yaml_content = """
chunking:
  strategy: header_aware
  chunk_size: 256
  chunk_overlap: 32

retrieval:
  mode: hybrid
  dense_top_k: 10
  sparse_top_k: 10
  rrf_k: 30
  use_rerank: true

refusal:
  enabled: true
  strategy: margin
  margin: 0.2
"""
        config_file = tmp_path / "test.yaml"
        config_file.write_text(yaml_content, encoding="utf-8")

        config = PipelineConfig.from_yaml(config_file)
        assert config.chunking.strategy == "header_aware"
        assert config.chunking.chunk_size == 256
        assert config.retrieval.mode == "hybrid"
        assert config.retrieval.use_rerank is True
        assert config.refusal.enabled is True
        assert config.refusal.strategy == "margin"

    def test_load_with_defaults(self, tmp_path):
        yaml_content = """
chunking:
  strategy: fixed_size
"""
        config_file = tmp_path / "minimal.yaml"
        config_file.write_text(yaml_content, encoding="utf-8")

        config = PipelineConfig.from_yaml(config_file)
        assert config.chunking.strategy == "fixed_size"
        assert config.chunking.chunk_size == 512
        assert config.retrieval.mode == "dense"
        assert config.refusal.enabled is False

    def test_load_empty_yaml(self, tmp_path):
        config_file = tmp_path / "empty.yaml"
        config_file.write_text("", encoding="utf-8")

        config = PipelineConfig.from_yaml(config_file)
        assert config.chunking.strategy == "fixed_size"

    def test_invalid_strategy_raises(self, tmp_path):
        yaml_content = """
chunking:
  strategy: nonexistent_strategy
"""
        config_file = tmp_path / "bad.yaml"
        config_file.write_text(yaml_content, encoding="utf-8")

        with pytest.raises(ValueError):
            PipelineConfig.from_yaml(config_file)

    def test_invalid_retrieval_mode_raises(self, tmp_path):
        yaml_content = """
retrieval:
  mode: invalid_mode
"""
        config_file = tmp_path / "bad_ret.yaml"
        config_file.write_text(yaml_content, encoding="utf-8")

        with pytest.raises(ValueError):
            PipelineConfig.from_yaml(config_file)

    def test_unknown_key_raises(self, tmp_path):
        yaml_content = """
chunking:
  strategy: fixed_size
  typo_field: 123
"""
        config_file = tmp_path / "typo.yaml"
        config_file.write_text(yaml_content, encoding="utf-8")

        with pytest.raises(ValueError):
            PipelineConfig.from_yaml(config_file)


def test_query_enhance_config_defaults():
    """QueryEnhanceConfig 默认值应为 strategy=none。"""
    from raglab.settings import QueryEnhanceConfig

    cfg = QueryEnhanceConfig()
    assert cfg.strategy == "none"
    assert cfg.num_variants == 3
    assert cfg.qe_rrf_k == 60


def test_query_enhance_config_valid_strategies():
    """有效策略应能正常创建。"""
    from raglab.settings import QueryEnhanceConfig

    for strategy in ("none", "expansion", "self_query", "hyde"):
        cfg = QueryEnhanceConfig(strategy=strategy)
        assert cfg.strategy == strategy


def test_query_enhance_config_invalid_strategy():
    """无效策略应抛 ValueError。"""
    from raglab.settings import QueryEnhanceConfig

    with pytest.raises(ValueError, match="query_enhance.strategy"):
        QueryEnhanceConfig(strategy="invalid")


def test_pipeline_config_with_query_enhance(tmp_path):
    """PipelineConfig 应包含 query_enhance 字段，qe_rrf_k 可独立配置。"""
    yaml_content = """
chunking:
  strategy: fixed_size
retrieval:
  mode: dense
  rrf_k: 60
query_enhance:
  strategy: expansion
  num_variants: 3
  qe_rrf_k: 30
"""
    config_file = tmp_path / "query_enhance.yaml"
    config_file.write_text(yaml_content, encoding="utf-8")

    cfg = PipelineConfig.from_yaml(config_file)

    assert cfg.query_enhance.strategy == "expansion"
    assert cfg.query_enhance.num_variants == 3
    assert cfg.query_enhance.qe_rrf_k == 30
    assert cfg.retrieval.rrf_k == 60


def test_retrieval_config_gated_rerank_from_yaml(tmp_path):
    """RetrievalConfig 应正确解析 gated_rerank 字段。"""
    yaml_content = """
chunking:
  strategy: fixed_size
retrieval:
  mode: hybrid
  use_rerank: true
  gated_rerank: true
"""
    config_file = tmp_path / "gated_rerank.yaml"
    config_file.write_text(yaml_content, encoding="utf-8")

    cfg = PipelineConfig.from_yaml(config_file)

    assert cfg.retrieval.gated_rerank is True
    assert cfg.retrieval.use_rerank is True
