import io
import json
from unittest.mock import patch
import pytest

from arinst_studio.ai.gemini_client import GeminiError, analyze_spectrum_with_gemini, list_gemini_models


class _FakeResponse:
    def __init__(self, payload: dict) -> None:
        self._data = json.dumps(payload).encode("utf-8")

    def read(self) -> bytes:
        return self._data

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def test_gemini_requires_api_key():
    with pytest.raises(GeminiError):
        analyze_spectrum_with_gemini(api_key="", prompt="test", metrics_summary="summary")


def test_gemini_sends_multimodal_payload():
    fake_resp = _FakeResponse(
        {"candidates": [{"content": {"parts": [{"text": "Фильтр настроен на 2440 МГц."}]}}]}
    )
    captured = {}

    def fake_urlopen(req, timeout=30):
        captured["url"] = req.full_url
        captured["body"] = json.loads(req.data.decode("utf-8"))
        return fake_resp

    with patch("urllib.request.urlopen", side_effect=fake_urlopen):
        result = analyze_spectrum_with_gemini(
            api_key="AIzaFakeKey",
            prompt="Проанализируй АЧХ",
            metrics_summary="BW -3dB = 22.4 MHz",
            image_png_bytes=b"\x89PNG\r\n\x1a\nfake",
        )

    assert "2440" in result
    parts = captured["body"]["contents"][0]["parts"]
    assert len(parts) == 2
    assert "BW -3dB = 22.4 MHz" in parts[0]["text"]
    assert parts[1]["inlineData"]["mimeType"] == "image/png"


def test_list_gemini_models_filters_generate_content():
    fake_resp = _FakeResponse(
        {
            "models": [
                {"name": "models/gemini-3.5-flash-lite", "supportedGenerationMethods": ["generateContent"]},
                {"name": "models/gemini-3.5-flash", "supportedGenerationMethods": ["generateContent"]},
                {"name": "models/embedding-001", "supportedGenerationMethods": ["embedContent"]},
            ]
        }
    )
    with patch("urllib.request.urlopen", return_value=fake_resp):
        models = list_gemini_models("AIzaFakeKey")
    assert models == ["gemini-3.5-flash", "gemini-3.5-flash-lite"]
