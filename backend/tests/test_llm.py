import json

import httpx
import pytest

from app.config import get_settings
from app.services import llm

KEY = "gsk_test_secret_key_123"
MESSAGES = [{"role": "user", "content": "Hello"}]


def reply(text="Hi there"):
    return httpx.Response(200, json={"choices": [{"message": {"content": text}}]})


@pytest.fixture
def configured(monkeypatch):
    monkeypatch.setattr(get_settings(), "llm_api_key", KEY)
    monkeypatch.setattr(get_settings(), "llm_base_url", "https://llm.example.test/v1/")
    monkeypatch.setattr(get_settings(), "llm_model", "test-model")
    monkeypatch.setattr(llm, "_sleep", lambda seconds: None)  # no real waiting in tests


def fake_provider(monkeypatch, handler):
    """Replace the network with a function that returns canned responses; records the requests."""
    requests = []

    def wrapped(request):
        requests.append(request)
        return handler(request)

    monkeypatch.setattr(llm, "_new_client", lambda: httpx.Client(transport=httpx.MockTransport(wrapped)))
    return requests


def test_not_configured_raises_without_any_request(monkeypatch):
    requests = fake_provider(monkeypatch, lambda request: reply())
    assert llm.is_configured() is False
    with pytest.raises(llm.LLMError, match="not configured"):
        llm.complete(MESSAGES)
    assert requests == []


def test_successful_call_sends_the_expected_request(configured, monkeypatch):
    requests = fake_provider(monkeypatch, lambda request: reply("  Hello!  "))
    assert llm.is_configured() is True
    assert llm.complete(MESSAGES, temperature=0.1, max_tokens=50) == "Hello!"

    request = requests[0]
    assert str(request.url) == "https://llm.example.test/v1/chat/completions"
    assert request.headers["authorization"] == f"Bearer {KEY}"
    body = json.loads(request.content)
    assert body["model"] == "test-model"
    assert body["messages"] == MESSAGES
    assert body["temperature"] == 0.1 and body["max_tokens"] == 50
    assert "response_format" not in body


def test_json_mode_asks_for_a_json_object(configured, monkeypatch):
    requests = fake_provider(monkeypatch, lambda request: reply('{"ok": true}'))
    assert llm.complete_json(MESSAGES) == {"ok": True}
    assert json.loads(requests[0].content)["response_format"] == {"type": "json_object"}


def test_retries_after_a_rate_limit_then_succeeds(configured, monkeypatch):
    answers = [httpx.Response(429), httpx.Response(503), reply("finally")]
    requests = fake_provider(monkeypatch, lambda request: answers.pop(0))
    assert llm.complete(MESSAGES) == "finally"
    assert len(requests) == 3


def test_gives_up_after_the_retries(configured, monkeypatch):
    requests = fake_provider(monkeypatch, lambda request: httpx.Response(500))
    with pytest.raises(llm.LLMError, match="unavailable"):
        llm.complete(MESSAGES)
    assert len(requests) == 3  # the first try plus two retries


def test_timeouts_and_connection_errors_are_retried_then_reported(configured, monkeypatch):
    def boom(request):
        raise httpx.ConnectTimeout("slow")

    requests = fake_provider(monkeypatch, boom)
    with pytest.raises(llm.LLMError, match="timed out"):
        llm.complete(MESSAGES)
    assert len(requests) == 3

    def refused(request):
        raise httpx.ConnectError("down")

    fake_provider(monkeypatch, refused)
    with pytest.raises(llm.LLMError, match="could not be reached"):
        llm.complete(MESSAGES)


def test_bad_key_is_not_retried_and_never_leaks(configured, monkeypatch):
    requests = fake_provider(monkeypatch, lambda request: httpx.Response(401, json={"error": {"message": "bad"}}))
    with pytest.raises(llm.LLMError) as caught:
        llm.complete(MESSAGES)
    assert "API key" in str(caught.value)
    assert KEY not in str(caught.value)
    assert len(requests) == 1


def test_other_client_errors_show_the_provider_message_and_are_not_retried(configured, monkeypatch):
    requests = fake_provider(
        monkeypatch, lambda request: httpx.Response(400, json={"error": {"message": "model not found"}})
    )
    with pytest.raises(llm.LLMError, match="status 400.*model not found"):
        llm.complete(MESSAGES)
    assert len(requests) == 1


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(200, json={"unexpected": 1}),
        httpx.Response(200, json={"choices": []}),
        httpx.Response(200, text="not json at all"),
        httpx.Response(200, json={"choices": [{"message": {"content": "   "}}]}),
    ],
)
def test_unexpected_replies_are_reported(configured, monkeypatch, response):
    fake_provider(monkeypatch, lambda request: response)
    with pytest.raises(llm.LLMError):
        llm.complete(MESSAGES)


def test_parse_json_reply_accepts_common_model_habits():
    assert llm.parse_json_reply('{"a": 1}') == {"a": 1}
    assert llm.parse_json_reply('```json\n{"a": 1}\n```') == {"a": 1}
    assert llm.parse_json_reply('Sure! Here it is:\n{"a": {"b": 2}}\nHope that helps.') == {"a": {"b": 2}}


@pytest.mark.parametrize("text", ["", "no json here", "[1, 2, 3]", '{"a": ', "42"])
def test_parse_json_reply_rejects_everything_else(text):
    with pytest.raises(llm.LLMError, match="valid JSON"):
        llm.parse_json_reply(text)
        