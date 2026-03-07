import pytest

from raglab.eval.metrics import mean_reciprocal_rank, recall_at_k


class TestRecallAtK:
    def test_perfect_recall(self):
        assert recall_at_k(["a", "b"], ["a", "b", "c"], k=5) == 1.0

    def test_partial_recall(self):
        assert recall_at_k(["a", "b"], ["a", "c", "d"], k=5) == 0.5

    def test_no_recall(self):
        assert recall_at_k(["a"], ["b", "c", "d"], k=5) == 0.0

    def test_k_limits_retrieved(self):
        """relevant doc 在 position 6，k=5 应该 miss。"""
        assert recall_at_k(["a"], ["b", "c", "d", "e", "f", "a"], k=5) == 0.0

    def test_k_includes_relevant(self):
        assert recall_at_k(["a"], ["b", "c", "d", "e", "a"], k=5) == 1.0

    def test_empty_relevant_returns_zero(self):
        assert recall_at_k([], ["a", "b"], k=5) == 0.0

    def test_empty_retrieved_returns_zero(self):
        assert recall_at_k(["a"], [], k=5) == 0.0

    def test_duplicate_relevant_counted_once(self):
        """relevant 有重复 id 时不影响计算。"""
        assert recall_at_k(["a", "a"], ["a", "b"], k=5) == 1.0

    def test_duplicate_retrieved_counted_once(self):
        assert recall_at_k(["a", "b"], ["a", "a", "b"], k=5) == 1.0


class TestMeanReciprocalRank:
    def test_relevant_at_rank_1(self):
        assert mean_reciprocal_rank(["a"], ["a", "b", "c"]) == 1.0

    def test_relevant_at_rank_2(self):
        assert mean_reciprocal_rank(["a"], ["b", "a", "c"]) == 0.5

    def test_relevant_at_rank_3(self):
        assert mean_reciprocal_rank(["a"], ["b", "c", "a"]) == pytest.approx(1 / 3)

    def test_no_relevant_found(self):
        assert mean_reciprocal_rank(["a"], ["b", "c", "d"]) == 0.0

    def test_first_relevant_wins(self):
        """多个 relevant doc 时，取第一个出现的排名。"""
        assert mean_reciprocal_rank(["a", "b"], ["c", "a", "b"]) == 0.5

    def test_empty_relevant(self):
        assert mean_reciprocal_rank([], ["a", "b"]) == 0.0

    def test_empty_retrieved(self):
        assert mean_reciprocal_rank(["a"], []) == 0.0
