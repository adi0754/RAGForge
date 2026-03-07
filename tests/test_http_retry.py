from __future__ import annotations

import httpx
import pytest

from raglab.http_retry import (
    compute_retry_wait,
    compute_transport_retry_wait,
    is_retryable_status,
    parse_retry_after,
)


def test_parse_retry_after_valid_integer():
    assert parse_retry_after("10") == 10.0


def test_parse_retry_after_valid_float():
    assert parse_retry_after("3.5") == 3.5


def test_parse_retry_after_empty():
    assert parse_retry_after("") == 0.0


def test_parse_retry_after_whitespace():
    assert parse_retry_after("  ") == 0.0


def test_parse_retry_after_negative():
    assert parse_retry_after("-5") == 0.0


def test_parse_retry_after_non_numeric():
    assert parse_retry_after("abc") == 0.0


# --- is_retryable_status ---


def test_retryable_429():
    assert is_retryable_status(429) is True


def test_retryable_403_with_limit():
    assert is_retryable_status(403, body="rate limit exceeded") is True


def test_retryable_403_with_quota():
    assert is_retryable_status(403, body="quota exceeded") is True


def test_not_retryable_403_without_keywords():
    assert is_retryable_status(403, body="forbidden") is False


def test_retryable_500():
    assert is_retryable_status(500) is True


def test_retryable_502():
    assert is_retryable_status(502) is True


def test_not_retryable_400():
    assert is_retryable_status(400) is False


def test_not_retryable_401():
    assert is_retryable_status(401) is False


def test_not_retryable_200():
    assert is_retryable_status(200) is False


# --- compute_retry_wait ---

import random as random_module


def test_retry_wait_429_attempt0(monkeypatch):
    monkeypatch.setattr(random_module, "uniform", lambda a, b: 0.0)
    assert compute_retry_wait(429, 0) == 6.0


def test_retry_wait_429_attempt3(monkeypatch):
    monkeypatch.setattr(random_module, "uniform", lambda a, b: 0.0)
    assert compute_retry_wait(429, 3) == 32.0


def test_retry_wait_429_with_retry_after(monkeypatch):
    monkeypatch.setattr(random_module, "uniform", lambda a, b: 0.0)
    assert compute_retry_wait(429, 0, retry_after=20.0) == 20.0


def test_retry_wait_500_attempt0(monkeypatch):
    monkeypatch.setattr(random_module, "uniform", lambda a, b: 0.0)
    assert compute_retry_wait(500, 0) == 2.0


def test_retry_wait_cap_at_120(monkeypatch):
    monkeypatch.setattr(random_module, "uniform", lambda a, b: 0.0)
    assert compute_retry_wait(429, 10) == 120.0


def test_retry_wait_jitter_adds(monkeypatch):
    monkeypatch.setattr(random_module, "uniform", lambda a, b: b)
    assert compute_retry_wait(429, 0) == 7.2


# --- compute_transport_retry_wait ---


def test_transport_wait_attempt0(monkeypatch):
    monkeypatch.setattr(random_module, "uniform", lambda a, b: 0.0)
    assert compute_transport_retry_wait(0) == 1.0


def test_transport_wait_attempt3(monkeypatch):
    monkeypatch.setattr(random_module, "uniform", lambda a, b: 0.0)
    assert compute_transport_retry_wait(3) == 8.0


def test_transport_wait_cap_at_30(monkeypatch):
    monkeypatch.setattr(random_module, "uniform", lambda a, b: 0.0)
    assert compute_transport_retry_wait(10) == 30.0


def test_transport_wait_jitter(monkeypatch):
    monkeypatch.setattr(random_module, "uniform", lambda a, b: b)
    assert compute_transport_retry_wait(0) == 1.2


# --- retry_request ---

import httpx as httpx_module


def _build_response(
    status_code: int,
    text: str = "",
    headers: dict | None = None,
) -> httpx.Response:
    request = httpx.Request("POST", "https://example.test/api")
    response = httpx.Response(status_code, text=text, request=request)
    if headers:
        response.headers.update(headers)
    return response


class TestRetryRequest:
    def test_success_on_first_try(self, monkeypatch):
        monkeypatch.setattr(random_module, "uniform", lambda a, b: 0.0)
        calls = []

        def do_request():
            calls.append(1)
            return _build_response(200, text='{"ok": true}')

        from raglab.http_retry import retry_request

        response = retry_request(do_request, max_retries=3, logger_name="Test")
        assert response.status_code == 200
        assert len(calls) == 1

    def test_retries_on_500_then_succeeds(self, monkeypatch):
        monkeypatch.setattr(random_module, "uniform", lambda a, b: 0.0)
        import raglab.http_retry as retry_module

        monkeypatch.setattr(retry_module.time, "sleep", lambda _: None)
        calls = []

        def do_request():
            calls.append(1)
            if len(calls) == 1:
                return _build_response(500, text="error")
            return _build_response(200, text='{"ok": true}')

        from raglab.http_retry import retry_request

        response = retry_request(do_request, max_retries=3, logger_name="Test")
        assert response.status_code == 200
        assert len(calls) == 2

    def test_retries_on_transport_error_then_succeeds(self, monkeypatch):
        monkeypatch.setattr(random_module, "uniform", lambda a, b: 0.0)
        import raglab.http_retry as retry_module

        monkeypatch.setattr(retry_module.time, "sleep", lambda _: None)
        calls = []

        def do_request():
            calls.append(1)
            if len(calls) == 1:
                raise httpx_module.RemoteProtocolError("connection lost")
            return _build_response(200, text='{"ok": true}')

        from raglab.http_retry import retry_request

        response = retry_request(do_request, max_retries=3, logger_name="Test")
        assert response.status_code == 200
        assert len(calls) == 2

    def test_raises_after_max_retries_exhausted(self, monkeypatch):
        monkeypatch.setattr(random_module, "uniform", lambda a, b: 0.0)
        import raglab.http_retry as retry_module

        monkeypatch.setattr(retry_module.time, "sleep", lambda _: None)

        def do_request():
            return _build_response(500, text="error")

        from raglab.http_retry import retry_request

        with pytest.raises(httpx_module.HTTPStatusError):
            retry_request(do_request, max_retries=2, logger_name="Test")

    def test_raises_transport_after_max_retries(self, monkeypatch):
        monkeypatch.setattr(random_module, "uniform", lambda a, b: 0.0)
        import raglab.http_retry as retry_module

        monkeypatch.setattr(retry_module.time, "sleep", lambda _: None)

        def do_request():
            raise httpx_module.RemoteProtocolError("connection lost")

        from raglab.http_retry import retry_request

        with pytest.raises(httpx_module.RemoteProtocolError):
            retry_request(do_request, max_retries=2, logger_name="Test")

    def test_non_retryable_status_raises_immediately(self):
        calls = []

        def do_request():
            calls.append(1)
            return _build_response(400, text="bad request")

        from raglab.http_retry import retry_request

        with pytest.raises(httpx_module.HTTPStatusError):
            retry_request(do_request, max_retries=3, logger_name="Test")
        assert len(calls) == 1
