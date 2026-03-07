from raglab.generation.refusal import RefusalChecker, get_refusal_message


class TestRefusalCheckerThreshold:
    """threshold 策略：最高分 < threshold 则拒答。"""

    def test_empty_scores_should_refuse(self):
        checker = RefusalChecker(strategy="threshold", threshold=0.3)
        assert checker.should_refuse([]) is True

    def test_score_below_threshold_should_refuse(self):
        checker = RefusalChecker(strategy="threshold", threshold=0.3)
        assert checker.should_refuse([0.1, 0.05]) is True

    def test_score_equal_threshold_should_not_refuse(self):
        checker = RefusalChecker(strategy="threshold", threshold=0.3)
        assert checker.should_refuse([0.3, 0.1]) is False

    def test_score_above_threshold_should_not_refuse(self):
        checker = RefusalChecker(strategy="threshold", threshold=0.3)
        assert checker.should_refuse([0.8, 0.5]) is False

    def test_single_score_above_threshold(self):
        checker = RefusalChecker(strategy="threshold", threshold=0.3)
        assert checker.should_refuse([0.5]) is False

    def test_single_score_below_threshold(self):
        checker = RefusalChecker(strategy="threshold", threshold=0.3)
        assert checker.should_refuse([0.2]) is True


class TestRefusalCheckerMargin:
    """margin 策略：top1 - top2 < margin 则拒答。"""

    def test_margin_large_gap_should_not_refuse(self):
        checker = RefusalChecker(strategy="margin", margin=0.1)
        assert checker.should_refuse([0.9, 0.5]) is False

    def test_margin_small_gap_should_refuse(self):
        checker = RefusalChecker(strategy="margin", margin=0.1)
        assert checker.should_refuse([0.5, 0.45]) is True

    def test_margin_equal_gap_should_refuse(self):
        checker = RefusalChecker(strategy="margin", margin=0.1)
        assert checker.should_refuse([0.5, 0.4]) is True

    def test_margin_single_score_above_threshold_fallback(self):
        """不足两条时退化为 threshold 判断。"""
        checker = RefusalChecker(strategy="margin", threshold=0.3, margin=0.1)
        assert checker.should_refuse([0.5]) is False

    def test_margin_single_score_below_threshold_fallback(self):
        checker = RefusalChecker(strategy="margin", threshold=0.3, margin=0.1)
        assert checker.should_refuse([0.2]) is True

    def test_empty_scores_should_refuse(self):
        checker = RefusalChecker(strategy="margin", margin=0.1)
        assert checker.should_refuse([]) is True


class TestGetRefusalMessage:
    def test_returns_non_empty_string(self):
        msg = get_refusal_message()
        assert isinstance(msg, str)
        assert len(msg) > 0
        assert "Ant Design Vue" in msg
