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


def _safe_for_stdout(text: str) -> str:
    encoding = sys.stdout.encoding or "utf-8"
    return text.encode(encoding, errors="replace").decode(encoding, errors="replace")


def main() -> int:
    _bootstrap()

    parser = argparse.ArgumentParser(description="Check LLM API via LLM_* env.")
    parser.add_argument("prompt", nargs="?", default="请用一句话介绍你自己。", help="Prompt text.")
    parser.add_argument(
        "--system",
        default="你是一个简洁、可靠的助手。",
        help="System prompt.",
    )
    parser.add_argument("--context", default="", help="Optional context text.")
    parser.add_argument(
        "--dry-run", action="store_true", help="Print config only; no network call."
    )
    args = parser.parse_args()

    from raglab.generation.llm import create_llm_client

    client = create_llm_client()
    has_key = bool(client.api_key)

    if args.dry_run:
        print(f"LLM_BASE_URL={client.base_url}")
        print(f"LLM_MODEL={client.model}")
        print(f"LLM_API_KEY={'set' if has_key else 'missing'}")
        print(f"LLM_TEMPERATURE={client.temperature}")
        print(f"LLM_MAX_TOKENS={client.max_tokens}")
        return 0 if has_key else 2

    if not has_key:
        print("LLM_API_KEY is empty; please set it in .env", file=sys.stderr)
        return 2

    start = time.time()
    try:
        answer = client.generate(prompt=args.prompt, context=args.context, system=args.system)
    except Exception as exc:  # noqa: BLE001
        print(f"LLM check failed: {exc}", file=sys.stderr)
        return 1

    latency_ms = (time.time() - start) * 1000
    one_line = " ".join(str(answer).split())
    preview = _safe_for_stdout(one_line[:160])
    print(f"OK ({latency_ms:.0f} ms) model={client.model} answer_len={len(str(answer))}")
    print(f"preview: {preview}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
