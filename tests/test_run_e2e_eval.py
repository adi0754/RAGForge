import json
from pathlib import Path

from raglab.demo.cli import _resolve_e2e_output_path
from raglab.eval.run_e2e_eval import run_e2e_eval


def test_run_e2e_eval_uses_acceptance_metrics_and_quality_scores(tmp_path):
    eval_file = tmp_path / "eval.jsonl"
    eval_file.write_text(
        "\n".join(
            [
                json.dumps(
                    {
                        "id": "q1",
                        "question": "Button 怎么用？",
                        "relevant_doc_ids": ["button-zh-CN"],
                        "type": "answerable",
                    },
                    ensure_ascii=False,
                ),
                json.dumps(
                    {
                        "id": "q2",
                        "question": "React 版本怎么安装？",
                        "relevant_doc_ids": [],
                        "type": "unanswerable",
                    },
                    ensure_ascii=False,
                ),
            ]
        )
        + "\n",
        encoding="utf-8",
    )

    calls: list[tuple[str, str, list[dict]]] = []

    def rag_fn(question: str) -> dict:
        if question == "Button 怎么用？":
            return {
                "answer": "可以参考 Button 文档",
                "is_refused": False,
                "contexts": [{"text": "Button 文档内容"}],
            }
        return {"answer": "我不知道", "is_refused": True, "contexts": []}

    def judge_fn(question: str, answer: str, contexts: list[dict]) -> dict:
        calls.append((question, answer, contexts))
        return {"faithfulness": 1.0, "relevance": 0.5}

    output_file = tmp_path / "results.jsonl"
    summary = run_e2e_eval(
        eval_file=eval_file,
        rag_fn=rag_fn,
        output_file=output_file,
        judge_fn=judge_fn,
    )

    assert summary["num_questions"] == 2
    assert summary["acceptance_rate"] == 1.0
    assert summary["refusal_rate"] == 0.5
    assert summary["answerable_acceptance"] == 1.0
    assert summary["unanswerable_refusal_rate"] == 1.0
    assert summary["avg_faithfulness"] == 1.0
    assert summary["avg_relevance"] == 0.5
    assert "success_rate" not in summary
    assert "answerable_success" not in summary
    assert "unanswerable_success" not in summary
    assert len(calls) == 1

    lines = output_file.read_text(encoding="utf-8").splitlines()
    written_summary = json.loads(lines[0])
    records = [json.loads(line) for line in lines[1:] if line.strip()]

    assert "acceptance_rate" in written_summary
    assert "success_rate" not in written_summary
    assert records[0]["faithfulness"] == 1.0
    assert records[0]["relevance"] == 0.5
    assert records[1]["faithfulness"] == 0.0
    assert records[1]["relevance"] == 0.0
    assert len(lines) == 3


def test_resolve_e2e_output_path_uses_config_stem_by_default():
    output = _resolve_e2e_output_path(Path("configs/qe_self_query.yaml"), None)
    assert output == Path("results/e2e_qe_self_query.jsonl")


def test_resolve_e2e_output_path_keeps_explicit_output():
    explicit = Path("custom/results.jsonl")
    output = _resolve_e2e_output_path(Path("configs/qe_self_query.yaml"), explicit)
    assert output == explicit
