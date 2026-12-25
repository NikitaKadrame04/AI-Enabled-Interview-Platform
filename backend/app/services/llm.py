import json
import re
import time

import httpx

from app.config import get_settings

RETRY_STATUS = {429, 500, 502, 503, 504}  # worth trying again: rate limit or a temporary server problem
BACKOFF_SECONDS = (1, 3)  # wait before the 2nd and 3rd attempt


class LLMError(Exception):
    """The language model could not be used. The message is safe to show to the user and
    never contains the API key."""


def is_configured() -> bool:
    return bool(get_settings().llm_api_key.strip())


def _new_client() -> httpx.Client:
    return httpx.Client(timeout=httpx.Timeout(get_settings().llm_timeout_seconds))


def _sleep(seconds: float) -> None:
    time.sleep(seconds)


def _provider_message(response: httpx.Response) -> str:
    """The short error text the provider sent back, if there is one."""
    try:
        message = response.json()["error"]["message"]
    except Exception:
        return ""
    return str(message)[:200]


def complete(
    messages: list[dict],
    *,
    temperature: float = 0.4,
    max_tokens: int = 800,
    json_mode: bool = False,
) -> str:
    """Send a chat to the language model and return the reply text. Raises LLMError on any failure."""
    settings = get_settings()
    if not is_configured():
        raise LLMError("The language model is not configured. Set LLM_API_KEY in backend/.env.")

    payload = {
    "model": settings.llm_model,
    "messages": messages,
    "temperature": temperature,
    "max_completion_tokens": max_tokens,
    }

# Configure Groq GPT-OSS reasoning models.
    if "gpt-oss" in settings.llm_model.lower():
        payload["reasoning_effort"] = "low"
        payload["include_reasoning"] = False

    if json_mode:
        payload["response_format"] = {"type": "json_object"}
    headers = {"Authorization": f"Bearer {settings.llm_api_key}"}
    url = settings.llm_base_url.rstrip("/") + "/chat/completions"

    attempts = settings.llm_max_retries + 1
    last_problem = "unknown problem"
    for attempt in range(attempts):
        if attempt > 0:
            _sleep(BACKOFF_SECONDS[min(attempt - 1, len(BACKOFF_SECONDS) - 1)])
        try:
            with _new_client() as client:
                response = client.post(url, json=payload, headers=headers)
        except httpx.TimeoutException:
            last_problem = "the request timed out"
            continue
        except httpx.HTTPError:
            last_problem = "the provider could not be reached"
            continue

        if response.status_code in (401, 403):
            raise LLMError("The language model rejected the API key. Check LLM_API_KEY in backend/.env.")
        if response.status_code in RETRY_STATUS:
            last_problem = f"the provider answered with status {response.status_code}"
            continue
        if response.status_code >= 400:
            detail = _provider_message(response)
            raise LLMError(
                f"The language model request failed (status {response.status_code})"
                + (f": {detail}" if detail else ".")
            )

        try:
            result = response.json()
            choice = result["choices"][0]
            message = choice["message"]
            content = message.get("content")

        except (ValueError, KeyError, IndexError, TypeError):
            raise LLMError(
                "The language model sent a reply in an unexpected format."
            ) from None

        if isinstance(content, list):
            content = "".join(
            item.get("text", "")
            for item in content
                if isinstance(item, dict)
            )

        if not isinstance(content, str) or not content.strip():
            finish_reason = choice.get("finish_reason", "unknown")
            raise LLMError(
                f"The language model returned no text. "
                f"Finish reason: {finish_reason}."
            )

        return content.strip()

    raise LLMError(f"The language model is unavailable: {last_problem}.")


def parse_json_reply(text: str) -> dict:
    """Read a JSON object out of a model reply, tolerating code fences and text around it."""
    cleaned = text.strip()
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", cleaned, flags=re.IGNORECASE).strip()
    candidates = [cleaned]
    start, end = cleaned.find("{"), cleaned.rfind("}")
    if start != -1 and end > start:
        candidates.append(cleaned[start : end + 1])
    for candidate in candidates:
        try:
            value = json.loads(candidate)
        except ValueError:
            continue
        if isinstance(value, dict):
            return value
    raise LLMError("The language model did not return valid JSON.")


def complete_json(messages: list[dict], *, temperature: float = 0.3, max_tokens: int = 1200) -> dict:
    """Like complete(), but the reply must be a JSON object, which is returned as a dict."""
    return parse_json_reply(complete(messages, temperature=temperature, max_tokens=max_tokens, json_mode=True))