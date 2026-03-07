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

    parser = argparse.ArgumentParser(description="Check Embedding API via EMBED_* env.")
    parser.add_argument("text", nargs="?", default="hello world", help="Text to embed.")
    parser.add_argument(
        "--dry-run", action="store_true", help="Print config only; no network call."
    )
    args = parser.parse_args()

    from raglab.indexing.embeddings import create_embedding_client

    client = create_embedding_client()
    has_key = bool(client.api_key)

    if args.dry_run:
        print(f"EMBED_BASE_URL={client.base_url}")
        print(f"EMBED_MODEL={client.model}")
        print(f"EMBED_API_KEY={'set' if has_key else 'missing'}")
        print(f"EMBED_DIMENSION={client.dimension}")
        return 0 if has_key else 2

    if not has_key:
        print("EMBED_API_KEY is empty; please set it in .env", file=sys.stderr)
        return 2

    start = time.time()
    try:
        vecs = client.embed([args.text])
    except Exception as exc:  # noqa: BLE001
        print(f"Embedding check failed: {exc}", file=sys.stderr)
        return 1

    latency_ms = (time.time() - start) * 1000
    vec = vecs[0] if vecs else []
    preview = ", ".join(f"{float(x):.4f}" for x in vec[:6])
    print(f"OK ({latency_ms:.0f} ms) model={client.model} vector_len={len(vec)}")
    print(f"preview: [{preview}]")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
