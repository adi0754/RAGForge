import pytest

from raglab.indexing.bm25 import BM25Index, _tokenize


class TestTokenize:
    def test_english_lowercase(self):
        tokens = _tokenize("Hello World")
        assert "hello" in tokens
        assert "world" in tokens

    def test_chinese_unigrams(self):
        tokens = _tokenize("按钮")
        assert "按" in tokens
        assert "钮" in tokens

    def test_chinese_bigrams(self):
        tokens = _tokenize("按钮组件")
        assert "按钮" in tokens
        assert "钮组" in tokens
        assert "组件" in tokens

    def test_mixed_chinese_english(self):
        tokens = _tokenize("Button 按钮")
        assert "button" in tokens
        assert "按" in tokens
        assert "钮" in tokens

    def test_punctuation_removed(self):
        tokens = _tokenize("hello, world!")
        assert "," not in tokens
        assert "!" not in tokens

    def test_empty_string(self):
        tokens = _tokenize("")
        assert tokens == []


class TestBM25Index:
    @pytest.fixture()
    def sample_docs(self):
        return [
            {"id": "button-zh-CN", "text": "Button 按钮，用于触发一个操作"},
            {"id": "input-zh-CN", "text": "Input 输入框，用于接收用户输入"},
            {"id": "table-zh-CN", "text": "Table 表格，用于展示行列数据"},
        ]

    def test_search_returns_relevant(self, sample_docs):
        index = BM25Index.from_documents(sample_docs)
        results = index.search("按钮", top_k=2)
        assert len(results) == 2
        assert results[0]["id"] == "button-zh-CN"

    def test_search_top_k_limits_results(self, sample_docs):
        index = BM25Index.from_documents(sample_docs)
        results = index.search("按钮", top_k=1)
        assert len(results) == 1

    def test_search_result_has_score(self, sample_docs):
        index = BM25Index.from_documents(sample_docs)
        results = index.search("按钮", top_k=1)
        assert "score" in results[0]
        assert results[0]["score"] > 0

    def test_save_and_load(self, sample_docs, tmp_path):
        index = BM25Index.from_documents(sample_docs)
        save_path = tmp_path / "bm25.pkl"
        index.save(save_path)

        loaded = BM25Index.load(save_path)
        results = loaded.search("按钮", top_k=1)
        assert results[0]["id"] == "button-zh-CN"
