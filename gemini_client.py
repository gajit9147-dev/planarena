"""Minimal Gemini REST client (no SDK) with JSON-mode generation.

The API key only ever lives in the GEMINI_API_KEY environment
variable; it is never logged or written to disk.
"""
from __future__ import annotations

import json
import re
import time

import requests
from requests.adapters import HTTPAdapter

DEFAULT_MODEL = "gemini-3-flash-preview"
_API_BASE = "https://generativelanguage.googleapis.com/v1beta/models"
_TIMEOUT_SECONDS = 30
_MAX_ATTEMPTS = 3
_RETRY_BASE_SECONDS = 2
_RETRYABLE_STATUS = {429, 500, 502, 503, 504}
_CODE_FENCE_RE = re.compile(r"^\s*```(?:json)?\s*|\s*```\s*$", re.IGNORECASE)


class GeminiError(Exception):
    """Raised when Gemini cannot produce a usable answer."""


class GeminiClient:
    """Thin wrapper around the generateContent REST endpoint with connection pooling."""

    def __init__(self, api_key: str, model: str = DEFAULT_MODEL):
        cleaned_key = api_key.strip()
        if not cleaned_key:
            raise ValueError("api_key must not be empty")
        self._api_key = cleaned_key
        self.model = model.strip() or DEFAULT_MODEL
        self._session = requests.Session()
        adapter = HTTPAdapter(pool_connections=10, pool_maxsize=10)
        self._session.mount("https://", adapter)

    def close(self) -> None:
        """Close the underlying HTTP session."""
        self._session.close()

    def __enter__(self) -> "GeminiClient":
        return self

    def __exit__(self, *_exc: object) -> None:
        self.close()

    def generate_json(self, system_prompt: str, user_prompt: str) -> dict:
        """Generate one JSON object grounded in the given prompts."""
        url = f"{_API_BASE}/{self.model}:generateContent"
        body = {
            "system_instruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {
                "response_mime_type": "application/json",
                "temperature": 0.7,
                "max_output_tokens": 4096,
            },
        }
        payload = self._post_with_retry(url, body)
        return self._extract_json(payload)

    def _post_with_retry(self, url: str, body: dict) -> dict:
        """POST once, retrying transient failures with exponential backoff."""
        last_error = "unknown error"
        for attempt in range(1, _MAX_ATTEMPTS + 1):
            try:
                response = self._session.post(
                    url,
                    params={"key": self._api_key},
                    json=body,
                    timeout=_TIMEOUT_SECONDS,
                )
            except requests.RequestException as exc:
                last_error = str(exc)
            else:
                if response.status_code == 200:
                    return response.json()
                # Never include the URL (it carries the key) in errors.
                last_error = f"HTTP {response.status_code}: {response.text[:200]}"
                if response.status_code not in _RETRYABLE_STATUS:
                    break
            if attempt < _MAX_ATTEMPTS:
                time.sleep(_RETRY_BASE_SECONDS * (2 ** (attempt - 1)))
        raise GeminiError(last_error)

    @staticmethod
    def _extract_json(payload: dict) -> dict:
        """Pull the model's text out of the response and parse it as a JSON object."""
        try:
            text = payload["candidates"][0]["content"]["parts"][0]["text"]
        except (KeyError, IndexError, TypeError) as exc:
            raise GeminiError(f"unexpected response shape: {exc}") from exc
        cleaned = _CODE_FENCE_RE.sub("", str(text)).strip()
        try:
            parsed = json.loads(cleaned)
        except json.JSONDecodeError as exc:
            raise GeminiError(f"model returned invalid JSON: {exc}") from exc
        if not isinstance(parsed, dict):
            raise GeminiError("model returned JSON that is not an object")
        return parsed
