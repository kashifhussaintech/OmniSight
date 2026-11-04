"""Provider-independent local LLM connection for OmniSight."""

import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class LLMProviderError(RuntimeError):
    """Raised when an LLM provider cannot complete a request."""


class OllamaProvider:
    """Connects OmniSight to a locally running Ollama model."""

    def __init__(
        self,
        base_url="http://127.0.0.1:11434",
        model="qwen2.5:1.5b",
        timeout=120,
    ):
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout = timeout

    def generate(
        self,
        prompt,
        system=None,
        temperature=0.1,
        format_json=False,
    ):
        """Generate a text response using the configured Ollama model."""

        if not isinstance(prompt, str) or not prompt.strip():
            raise ValueError("Prompt must be a non-empty string.")

        messages = []

        if system:
            messages.append({
                "role": "system",
                "content": system,
            })

        messages.append({
            "role": "user",
            "content": prompt,
        })

        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": temperature,
            },
        }

        if format_json:
            payload["format"] = "json"

        request = Request(
            url=f"{self.base_url}/api/chat",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        try:
            with urlopen(request, timeout=self.timeout) as response:
                result = json.loads(response.read().decode("utf-8"))

        except HTTPError as exc:
            details = exc.read().decode("utf-8", errors="replace")
            raise LLMProviderError(
                f"Ollama returned HTTP {exc.code}: {details[:500]}"
            ) from exc

        except (URLError, TimeoutError, OSError) as exc:
            raise LLMProviderError(
                f"Could not connect to Ollama: {exc}"
            ) from exc

        except json.JSONDecodeError as exc:
            raise LLMProviderError(
                "Ollama returned an invalid JSON response."
            ) from exc

        message = result.get("message", {})
        content = message.get("content")

        if not isinstance(content, str) or not content.strip():
            raise LLMProviderError(
                "Ollama returned an empty or invalid model response."
            )

        return content.strip()
