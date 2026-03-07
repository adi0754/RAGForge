"""_retrieve_with_qe 编排测试。"""

from __future__ import annotations

from unittest.mock import MagicMock, patch


def _make_cfg(
    strategy: str = "none", qe_rrf_k: int = 60, dense_top_k: int = 5, sparse_top_k: int = 5
):
    cfg = MagicMock()
    cfg.query_enhance.strategy = strategy
    cfg.query_enhance.qe_rrf_k = qe_rrf_k
    cfg.query_enhance.num_variants = 3
    cfg.retrieval.dense_top_k = dense_top_k
    cfg.retrieval.sparse_top_k = sparse_top_k
    cfg.retrieval.mode = "hybrid"
    cfg.retrieval.use_rerank = False
    cfg.retrieval.gated_rerank = False
    return cfg


def _make_results(n: int, component: str = "") -> list[dict]:
    return [
        {
            "id": str(index),
            "score": 1.0 / (index + 1),
            "metadata": {"component": component},
        }
        for index in range(n)
    ]


def test_none_strategy_single_retrieve():
    """none 策略：直接调用检索。"""
    from raglab.demo import cli as cli_mod
    from raglab.retrieval.query_enhance import QueryEnhancer

    mock_retriever = MagicMock()
    mock_retriever.search.return_value = _make_results(5)
    enhancer = QueryEnhancer(strategy="none")
    cfg = _make_cfg(strategy="none")

    results = cli_mod._retrieve_with_qe("test query", mock_retriever, cfg, enhancer)

    mock_retriever.search.assert_called_once()
    assert len(results) == 5


def test_expansion_uses_qe_rrf_k():
    """expansion 融合应使用 qe_rrf_k。"""
    from raglab.demo import cli as cli_mod
    from raglab.retrieval.query_enhance import QueryEnhanceResult

    mock_retriever = MagicMock()
    mock_retriever.search.return_value = _make_results(5)

    enhancer = MagicMock()
    enhancer.strategy = "expansion"
    enhancer.enhance.return_value = QueryEnhanceResult(queries=["q1", "q2", "q3"])

    cfg = _make_cfg(strategy="expansion", qe_rrf_k=30, dense_top_k=5)

    with patch("raglab.demo.cli.reciprocal_rank_fusion") as mock_rrf:
        mock_rrf.return_value = _make_results(5)
        cli_mod._retrieve_with_qe("test", mock_retriever, cfg, enhancer)

        _, kwargs = mock_rrf.call_args
        assert kwargs["k"] == 30


def test_self_query_expands_pool_before_filter():
    """self_query 应先扩池再过滤。"""
    from raglab.demo import cli as cli_mod
    from raglab.retrieval.query_enhance import QueryEnhanceResult

    mock_retriever = MagicMock()
    mock_retriever.search.return_value = _make_results(15, component="button")

    enhancer = MagicMock()
    enhancer.strategy = "self_query"
    enhancer.enhance.return_value = QueryEnhanceResult(
        queries=["Button 怎么用？"],
        component_filter=["button"],
        filter_mode="hard",
    )

    cfg = _make_cfg(strategy="self_query", dense_top_k=5, sparse_top_k=5)

    cli_mod._retrieve_with_qe("Button 怎么用？", mock_retriever, cfg, enhancer)

    call_kwargs = mock_retriever.search.call_args[1]
    assert call_kwargs["final_top_k"] > 5


def test_hyde_dense_only_path():
    """hyde 的假设性文档应额外走一次 dense 检索。"""
    from raglab.demo import cli as cli_mod
    from raglab.retrieval.query_enhance import QueryEnhanceResult

    mock_dense = MagicMock()
    mock_dense.search.return_value = _make_results(5)

    enhancer = MagicMock()
    enhancer.strategy = "hyde"
    enhancer.enhance.return_value = QueryEnhanceResult(
        queries=["Button 有哪些类型？"],
        hyde_query="Button 组件通过 type 属性设置类型，支持 primary、ghost 等。",
    )

    cfg = _make_cfg(strategy="hyde", dense_top_k=5)

    with patch("raglab.demo.cli.reciprocal_rank_fusion") as mock_rrf:
        mock_rrf.return_value = _make_results(5)
        cli_mod._retrieve_with_qe("Button 有哪些类型？", mock_dense, cfg, enhancer)

        assert mock_dense.search.call_count == 2


def test_gated_rerank_skips_when_component_filter_present():
    """gated_rerank=True + component_filter 命中时应跳过 rerank。"""
    from raglab.demo import cli as cli_mod
    from raglab.retrieval.query_enhance import QueryEnhanceResult

    mock_retriever = MagicMock()
    mock_retriever.search.return_value = _make_results(5, component="button")

    mock_reranker = MagicMock()

    enhancer = MagicMock()
    enhancer.strategy = "self_query"
    enhancer.enhance.return_value = QueryEnhanceResult(
        queries=["Button 怎么用？"],
        component_filter=["button"],
        filter_mode="hard",
    )

    cfg = _make_cfg(strategy="self_query")
    cfg.retrieval.use_rerank = True
    cfg.retrieval.gated_rerank = True

    cli_mod._retrieve_with_qe("Button 怎么用？", mock_retriever, cfg, enhancer, mock_reranker)

    mock_reranker.rerank.assert_not_called()
