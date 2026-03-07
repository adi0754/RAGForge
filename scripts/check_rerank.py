from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

from dotenv import load_dotenv


def _bootstrap() -> Path:
    root = Path(__file__).resolve().parents[1]
    load_dotenv(root / ".env", override=False)
    sys.path.insert(0, str(root / "src"))
    return root


def main() -> int:
    _bootstrap()

    parser = argparse.ArgumentParser(description="Check Reranker API via RERANK_* env.")
    parser.add_argument("--query", default="Button 怎么禁用？", help="Rerank query.")
    parser.add_argument("--top-n", type=int, default=3, help="Return top N.")
    parser.add_argument(
        "--dry-run", action="store_true", help="Print config only; no network call."
    )
    args = parser.parse_args()

    from raglab.retrieval.rerank import create_reranker

    reranker = create_reranker()
    has_key = bool(reranker.api_key)

    if args.dry_run:
        print(f"RERANK_BASE_URL={reranker.base_url}")
        print(f"RERANK_MODEL={reranker.model}")
        print(f"RERANK_API_KEY={'set' if has_key else 'missing'}")
        return 0 if has_key else 2

    if not has_key:
        print("RERANK_API_KEY is empty; please set it in .env", file=sys.stderr)
        return 2

    docs = [
        {"doc_id": "d1", "text": "Button 可以通过 disabled 属性禁用。"},
        {"doc_id": "d2", "text": "Input 支持 allowClear、prefix、suffix 等属性。"},
        {"doc_id": "d3", "text": "Button 支持 primary/default/dashed/link/text 等类型。"},
    ]

    start = time.time()
    try:
        results = reranker.rerank(args.query, docs, top_n=args.top_n)
    except Exception as exc:  # noqa: BLE001
        print(f"Rerank check failed: {exc}", file=sys.stderr)
        return 1

    latency_ms = (time.time() - start) * 1000
    print(f"OK ({latency_ms:.0f} ms) model={reranker.model}")
    for i, r in enumerate(results, start=1):
        score = r.get("rerank_score", 0.0)
        doc_id = r.get("doc_id", "")
        print(f"{i}. {doc_id} score={score}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
