import json
from unittest.mock import MagicMock, patch
from urllib.error import HTTPError, URLError

import pytest

from src.llm_provider import LLMProviderError, OllamaProvider


def mock_raw_response(data):
    response = MagicMock()
    response.read.return_value = data
    response.__enter__.return_value = response
    response.__exit__.return_value = False
    return response


def mock_response(data):
    return mock_raw_response(json.dumps(data).encode("utf-8"))


def test_successful_generation():
    response = mock_response({
        "message": {"content": "  Diagnosis completed.  "}
    })

    with patch("src.llm_provider.urlopen", return_value=response):
        result = OllamaProvider().generate("Analyze this failure")

    assert result == "Diagnosis completed."


def test_system_prompt_and_json_mode():
    response = mock_response({
        "message": {"content": '{"status": "ok"}'}
    })

    with patch("src.llm_provider.urlopen", return_value=response) as mocked:
        OllamaProvider().generate(
            "Return a diagnosis",
            system="You are an expert QA engineer.",
            temperature=0.2,
            format_json=True,
        )

    request = mocked.call_args.args[0]
    payload = json.loads(request.data.decode("utf-8"))

    assert payload["format"] == "json"
    assert payload["options"]["temperature"] == 0.2
    assert payload["messages"][0]["role"] == "system"
    assert payload["messages"][1]["role"] == "user"


@pytest.mark.parametrize("prompt", ["", " ", None, 123])
def test_invalid_prompt_rejected(prompt):
    with pytest.raises(ValueError, match="non-empty string"):
        OllamaProvider().generate(prompt)


def test_http_error_is_translated():
    error = HTTPError(
        "http://127.0.0.1:11434/api/chat",
        500,
        "Internal Server Error",
        {},
        None,
    )
    error.read = lambda: b"Model unavailable"

    with patch("src.llm_provider.urlopen", side_effect=error):
        with pytest.raises(LLMProviderError, match="HTTP 500"):
            OllamaProvider().generate("Analyze failure")


def test_connection_error_is_translated():
    with patch(
        "src.llm_provider.urlopen",
        side_effect=URLError("Connection refused"),
    ):
        with pytest.raises(LLMProviderError, match="Could not connect"):
            OllamaProvider().generate("Analyze failure")


def test_timeout_is_translated():
    with patch(
        "src.llm_provider.urlopen",
        side_effect=TimeoutError("Request timed out"),
    ):
        with pytest.raises(LLMProviderError, match="Could not connect"):
            OllamaProvider().generate("Analyze failure")


def test_invalid_json_response_is_translated():
    response = mock_raw_response(b"not valid json")

    with patch("src.llm_provider.urlopen", return_value=response):
        with pytest.raises(LLMProviderError, match="invalid JSON"):
            OllamaProvider().generate("Analyze failure")


def test_invalid_utf8_response_is_rejected():
    response = mock_raw_response(b"\xff\xfe")

    with patch("src.llm_provider.urlopen", return_value=response):
        with pytest.raises(LLMProviderError):
            OllamaProvider().generate("Analyze failure")


@pytest.mark.parametrize("result", [
    [],
    None,
    "unexpected response",
    {"message": None},
    {"message": {"content": None}},
    {"message": {"content": ""}},
    {"message": {"content": "   "}},
])
def test_invalid_response_structure_is_rejected(result):
    response = mock_response(result)

    with patch("src.llm_provider.urlopen", return_value=response):
        with pytest.raises(LLMProviderError):
            OllamaProvider().generate("Analyze failure")


def test_request_uses_configured_url_model_and_timeout():
    response = mock_response({
        "message": {"content": "ok"}
    })

    with patch("src.llm_provider.urlopen", return_value=response) as mocked:
        provider = OllamaProvider(
            base_url="http://localhost:11434/",
            model="qwen2.5:1.5b",
            timeout=30,
        )
        provider.generate("Analyze failure")

    request = mocked.call_args.args[0]

    assert request.full_url == "http://localhost:11434/api/chat"
    assert json.loads(request.data)["model"] == "qwen2.5:1.5b"
    assert mocked.call_args.kwargs["timeout"] == 30
