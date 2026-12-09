"""Unit tests for GeminiClient JSON extraction, validation, and retries."""
from unittest.mock import MagicMock

import pytest

from gemini_client import GeminiClient, GeminiError


def test_empty_api_key_rejected():
    with pytest.raises(ValueError):
        GeminiClient(api_key="   ")


def test_extract_json_strips_code_fences():
    payload = {
        "candidates": [
            {"content": {"parts": [{"text": "```json\n{\"ok\": true}\n```"}]}}
        ]
    }
    assert GeminiClient._extract_json(payload) == {"ok": True}


def test_extract_json_rejects_non_object():
    payload = {"candidates": [{"content": {"parts": [{"text": "[1, 2, 3]"}]}}]}
    with pytest.raises(GeminiError, match="not an object"):
        GeminiClient._extract_json(payload)


def test_post_retries_transient_status_then_succeeds(monkeypatch):
    client = GeminiClient(api_key="test-key")
    monkeypatch.setattr("gemini_client.time.sleep", lambda _s: None)

    fail_resp = MagicMock(status_code=503, text="unavailable")
    ok_resp = MagicMock(status_code=200)
    ok_resp.json.return_value = {
        "candidates": [{"content": {"parts": [{"text": '{"a": 1}'}]}}]
    }

    mock_post = MagicMock(side_effect=[fail_resp, ok_resp])
    monkeypatch.setattr(client._session, "post", mock_post)

    assert client.generate_json("sys", "usr") == {"a": 1}
    assert mock_post.call_count == 2
    client.close()


def test_post_does_not_retry_400(monkeypatch):
    client = GeminiClient(api_key="test-key")
    bad_resp = MagicMock(status_code=400, text="bad request")
    mock_post = MagicMock(return_value=bad_resp)
    monkeypatch.setattr(client._session, "post", mock_post)

    with pytest.raises(GeminiError, match="HTTP 400"):
        client.generate_json("sys", "usr")
    assert mock_post.call_count == 1
    client.close()
