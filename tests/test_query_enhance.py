"""QueryEnhancer 单元测试。"""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest


def test_none_strategy_returns_original():
    """none 策略应原样返回查询。"""
    from raglab.retrieval.query_enhance import QueryEnhancer

    enhancer = QueryEnhancer(strategy="none")
    result = enhancer.enhance("Button 怎么用？")

    assert result.queries == ["Button 怎么用？"]
    assert result.component_filter == []
    assert result.hyde_query == ""


def test_expansion_returns_multiple_queries():
    """expansion 策略应返回原始查询 + LLM 生成的变体。"""
    from raglab.retrieval.query_enhance import QueryEnhancer

    mock_llm = MagicMock()
    mock_llm.generate.return_value = "Button 组件的使用方法\n如何使用 Button\nButton 使用教程"

    enhancer = QueryEnhancer(strategy="expansion", llm_client=mock_llm, num_variants=3)
    result = enhancer.enhance("Button 怎么用？")

    assert result.queries[0] == "Button 怎么用？"
    assert len(result.queries) >= 2
    assert result.component_filter == []
    assert result.hyde_query == ""
    mock_llm.generate.assert_called_once()


def test_self_query_llm_result_in_known_components():
    """self_query LLM 提取结果在 known_components 内时，使用该结果。"""
    from raglab.retrieval.query_enhance import QueryEnhancer

    mock_llm = MagicMock()
    mock_llm.generate.return_value = "button"

    enhancer = QueryEnhancer(
        strategy="self_query",
        llm_client=mock_llm,
        known_components={"button", "table"},
    )
    result = enhancer.enhance("怎么设置按钮类型？")

    assert result.component_filter == ["button"]
    assert result.filter_mode == "hard"


def test_self_query_llm_hallucination_falls_back_to_empty():
    """LLM 提取到未知组件时必须回退为空过滤。"""
    from raglab.retrieval.query_enhance import QueryEnhancer

    mock_llm = MagicMock()
    mock_llm.generate.return_value = "nonexistent-component"

    enhancer = QueryEnhancer(
        strategy="self_query",
        llm_client=mock_llm,
        known_components={"button", "table"},
    )
    result = enhancer.enhance("什么是 xxx？")

    assert result.component_filter == []
    assert result.used_fallback is False


def test_self_query_no_component():
    """self_query 无组件名时返回空 filter。"""
    from raglab.retrieval.query_enhance import QueryEnhancer

    mock_llm = MagicMock()
    mock_llm.generate.return_value = ""

    enhancer = QueryEnhancer(
        strategy="self_query", llm_client=mock_llm, known_components={"button"}
    )
    result = enhancer.enhance("如何定制主题？")

    assert result.component_filter == []


def test_self_query_none_response_treated_as_empty():
    """provider 返回 None 时，应按空字符串处理而不是记为 fallback。"""
    from raglab.retrieval.query_enhance import QueryEnhancer

    mock_llm = MagicMock()
    mock_llm.generate.return_value = None

    enhancer = QueryEnhancer(strategy="self_query", llm_client=mock_llm, known_components={"button"})
    result = enhancer.enhance("如何定制主题？")

    assert result.component_filter == []
    assert result.used_fallback is False


def test_hyde_sets_hyde_query_field():
    """hyde 策略应把假设性回答写入 hyde_query。"""
    from raglab.retrieval.query_enhance import QueryEnhancer

    mock_llm = MagicMock()
    mock_llm.generate.return_value = (
        "Button 组件通过 type 属性设置按钮类型，支持 primary、ghost 等。"
    )

    enhancer = QueryEnhancer(strategy="hyde", llm_client=mock_llm)
    result = enhancer.enhance("Button 有哪些类型？")

    assert result.queries == ["Button 有哪些类型？"]
    assert result.hyde_query != ""
    assert result.component_filter == []


def test_none_strategy_no_llm_required():
    """none 策略不需要 LLM。"""
    from raglab.retrieval.query_enhance import QueryEnhancer

    enhancer = QueryEnhancer(strategy="none", llm_client=None)
    result = enhancer.enhance("test")

    assert result.queries == ["test"]


def test_expansion_without_llm_raises():
    """expansion 没有 LLM 时应抛异常。"""
    from raglab.retrieval.query_enhance import QueryEnhancer

    enhancer = QueryEnhancer(strategy="expansion", llm_client=None)
    with pytest.raises(ValueError, match="llm_client"):
        enhancer.enhance("test")


def test_self_query_rule_based_extracts_component():
    """self_query 规则匹配命中时不调用 LLM。"""
    from raglab.retrieval.query_enhance import QueryEnhancer

    enhancer = QueryEnhancer(
        strategy="self_query",
        llm_client=None,
        known_components={"button", "date-picker", "auto-complete"},
    )
    result = enhancer.enhance("Button 的 type 属性有哪些？")

    assert result.component_filter == ["button"]
    assert result.filter_mode == "hard"


def test_self_query_rule_based_multi_component_returns_or_mode():
    """多组件命中时应返回 OR 过滤模式。"""
    from raglab.retrieval.query_enhance import QueryEnhancer

    enhancer = QueryEnhancer(
        strategy="self_query",
        llm_client=None,
        known_components={"button", "date-picker"},
    )
    result = enhancer.enhance("Button 和 DatePicker 怎么联动？")

    assert result.component_filter == ["button", "date-picker"]
    assert result.filter_mode == "or"


def test_self_query_rule_based_no_match_falls_to_llm():
    """规则匹配失败时回退 LLM。"""
    from raglab.retrieval.query_enhance import QueryEnhancer

    mock_llm = MagicMock()
    mock_llm.generate.return_value = "transfer"

    enhancer = QueryEnhancer(
        strategy="self_query",
        llm_client=mock_llm,
        known_components={"button", "date-picker", "transfer"},
    )
    result = enhancer.enhance("穿梭框怎么用？")

    assert result.component_filter == ["transfer"]
    assert result.filter_mode == "hard"
    mock_llm.generate.assert_called_once()


def test_enhance_graceful_degradation_on_llm_failure():
    """LLM 调用失败时应回退原始查询，并标记 used_fallback。"""
    from raglab.retrieval.query_enhance import QueryEnhancer

    mock_llm = MagicMock()
    mock_llm.generate.side_effect = Exception("API timeout")

    enhancer = QueryEnhancer(strategy="expansion", llm_client=mock_llm)
    result = enhancer.enhance("Button 怎么用？")

    assert result.queries == ["Button 怎么用？"]
    assert result.component_filter == []
    assert result.used_fallback is True
