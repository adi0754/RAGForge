import httpx
import pytest

import raglab.http_retry as http_retry_module
from raglab.generation.llm import LLMClient
from raglab.generation import llm as llm_module


def _build_response(status_code: int, payload: dict | None = None, text: str = "") -> httpx.Response:
    request = httpx.Request("POST", "https://example.test/v1/chat/completions")
    if payload is not None:
        return httpx.Response(status_code, json=payload, request=request)
    return httpx.Response(status_code, text=text, request=request)


def _patch_client(monkeypatch: pytest.MonkeyPatch, steps: list[httpx.Response | Exception]) -> dict:
    state = {"calls": 0}

    class FakeClient:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def post(self, *args, **kwargs):
            step = steps[state["calls"]]
            state["calls"] += 1
            if isinstance(step, Exception):
                raise step
            return step

    monkeypatch.setattr(llm_module.httpx, "Client", FakeClient)
    monkeypatch.setattr(http_retry_module.time, "sleep", lambda *_: None)
    return state


def test_generate_retries_remote_protocol_error(monkeypatch: pytest.MonkeyPatch):
    state = _patch_client(
        monkeypatch,
        [
            httpx.RemoteProtocolError("Server disconnected without sending a response."),
            _build_response(
                200,
                {
                    "choices": [{"message": {"content": "ok"}}],
                },
            ),
        ],
    )
    client = LLMClient(base_url="https://example.test/v1", api_key=" sk-test ", model="demo-model")

    answer = client.generate(prompt="Q", context="C", system="S")

    assert answer == "ok"
    assert state["calls"] == 2
    assert client.api_key == "sk-test"


def test_generate_retries_5xx_then_success(monkeypatch: pytest.MonkeyPatch):
    state = _patch_client(
        monkeypatch,
        [
            _build_response(500, text="upstream error"),
            _build_response(
                200,
                {
                    "choices": [{"message": {"content": "retry-ok"}}],
                },
            ),
        ],
    )
    client = LLMClient(base_url="https://example.test/v1", api_key="sk-test", model="demo-model")

    answer = client.generate(prompt="Q")

    assert answer == "retry-ok"
    assert state["calls"] == 2


def test_generate_raises_after_transport_retry_exhausted(monkeypatch: pytest.MonkeyPatch):
    state = _patch_client(
        monkeypatch,
        [httpx.RemoteProtocolError("Server disconnected without sending a response.")] * 9,
    )
    client = LLMClient(base_url="https://example.test/v1", api_key="sk-test", model="demo-model")

    with pytest.raises(httpx.RemoteProtocolError):
        client.generate(prompt="Q")

    assert state["calls"] == 9
