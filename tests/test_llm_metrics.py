from unittest.mock import MagicMock

from raglab.eval.llm_metrics import _parse_score, score_faithfulness, score_relevance


class TestParseScore:
    def test_single_digit(self):
        assert _parse_score("2") == 1.0

    def test_digit_with_text(self):
        assert _parse_score("评分：1") == 0.5

    def test_zero(self):
        assert _parse_score("0") == 0.0

    def test_no_valid_digit(self):
        assert _parse_score("无法评估") == 0.0

    def test_multiline_with_digit(self):
        assert _parse_score("分析如下：\n综合评分：2") == 1.0

    def test_first_valid_digit_wins(self):
        assert _parse_score("1 分，因为 2 个理由") == 0.5

    def test_empty_string(self):
        assert _parse_score("") == 0.0


class TestScoreFaithfulness:
    def test_faithful_answer(self):
        llm = MagicMock()
        llm.generate.return_value = "2"
        score = score_faithfulness("问题", "回答", "参考资料", llm)
        assert score == 1.0
        assert llm.generate.call_count == 1

    def test_hallucinated_answer(self):
        llm = MagicMock()
        llm.generate.return_value = "0"
        score = score_faithfulness("问题", "回答", "参考资料", llm)
        assert score == 0.0

    def test_partial_faithful(self):
        llm = MagicMock()
        llm.generate.return_value = "1"
        score = score_faithfulness("问题", "回答", "参考资料", llm)
        assert score == 0.5


class TestScoreRelevance:
    def test_relevant_answer(self):
        llm = MagicMock()
        llm.generate.return_value = "2"
        score = score_relevance("问题", "回答", llm)
        assert score == 1.0

    def test_irrelevant_answer(self):
        llm = MagicMock()
        llm.generate.return_value = "0"
        score = score_relevance("问题", "回答", llm)
        assert score == 0.0

    def test_partial_relevant(self):
        llm = MagicMock()
        llm.generate.return_value = "1"
        score = score_relevance("问题", "回答", llm)
        assert score == 0.5
