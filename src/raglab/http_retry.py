"""HTTP request retry utilities."""
from __future__ import annotations

import logging
import random
import time
from collections.abc import Callable

import httpx


def parse_retry_after(header_value: str) -> float:
    value = header_value.strip()
    if not value:
        return 0.0
    try:
        return max(0.0, float(value))
    except ValueError:
        return 0.0


def is_retryable_status(status_code: int, body: str = "") -> bool:
    if status_code == 429:
        return True
    if status_code == 403:
        lower_body = body.lower()
        return any(token in lower_body for token in ("limit", "rate", "quota"))
    return status_code >= 500


def compute_retry_wait(status_code: int, attempt: int, retry_after: float = 0.0) -> float:
    if status_code == 429:
        base, floor_wait = 4.0, 6.0
    elif status_code >= 500:
        base, floor_wait = 2.0, 2.0
    else:
        base, floor_wait = 8.0, 8.0
    exp_wait = min(120.0, base * (2 ** attempt))
    core_wait = max(floor_wait, exp_wait, retry_after)
    jitter = random.uniform(0.0, min(2.0, core_wait * 0.2))
    return core_wait + jitter


def compute_transport_retry_wait(attempt: int) -> float:
    exp_wait = min(30.0, 1.0 * (2 ** attempt))
    jitter = random.uniform(0.0, min(1.0, exp_wait * 0.2))
    return exp_wait + jitter


def retry_request(
    request_fn: Callable[[], httpx.Response],
    *,
    max_retries: int = 8,
    logger_name: str = "HTTP",
) -> httpx.Response:
    """执行 HTTP 请求，自动处理可重试状态码和传输错误。"""
    logger = logging.getLogger(__name__)
    response: httpx.Response | None = None

    for attempt in range(max_retries + 1):
        try:
            response = request_fn()
        except httpx.TransportError as exc:
            if attempt >= max_retries:
                raise
            wait = compute_transport_retry_wait(attempt)
            logger.warning(
                "[%s] attempt=%d/%d transport_error=%s detail=%s | sleep %.1fs",
                logger_name,
                attempt + 1,
                max_retries,
                exc.__class__.__name__,
                str(exc)[:500],
                wait,
            )
            time.sleep(wait)
            continue

        if is_retryable_status(response.status_code, response.text) and attempt < max_retries:
            retry_after = parse_retry_after(response.headers.get("Retry-After", ""))
            wait = compute_retry_wait(response.status_code, attempt, retry_after)
            logger.warning(
                "[%s] attempt=%d/%d status=%d retry_after=%s body=%s | sleep %.1fs",
                logger_name,
                attempt + 1,
                max_retries,
                response.status_code,
                response.headers.get("Retry-After", ""),
                response.text[:500],
                wait,
            )
            time.sleep(wait)
            continue

        if not response.is_success:
            logger.error(
                "[%s] request failed status=%d body=%s",
                logger_name,
                response.status_code,
                response.text[:500],
            )
        response.raise_for_status()
        return response

    if response is None:
        raise RuntimeError(f"[{logger_name}] request failed before receiving HTTP response.")
    response.raise_for_status()
    return response
