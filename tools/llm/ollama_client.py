from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from pathlib import Path


OLLAMA_BASE_URL = "http://localhost:11434"
DEFAULT_MODEL = "qwen2.5-coder:7b"
LOG_PATH = Path("/workspace/private-ai-agent/logs/model_calls.log")


@dataclass
class OllamaResult:
    status: str
    model: str | None
    prompt: str | None
    response: str | None
    error: str | None = None


class OllamaClient:
    def __init__(self, base_url: str = OLLAMA_BASE_URL, default_model: str = DEFAULT_MODEL) -> None:
        self.base_url = base_url.rstrip("/")
        self.default_model = default_model

    def _log(self, result: OllamaResult) -> None:
        LOG_PATH.parent.mkdir(parents=True, exist_ok=True)

        event = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            **asdict(result),
        }

        with LOG_PATH.open("a", encoding="utf-8") as f:
            f.write(json.dumps(event, ensure_ascii=False) + "\n")

    def _post_json(self, path: str, payload: dict, timeout: int = 180) -> dict:
        url = f"{self.base_url}{path}"
        data = json.dumps(payload).encode("utf-8")

        request = urllib.request.Request(
            url,
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read().decode("utf-8")
            return json.loads(raw)

    def _get_json(self, path: str, timeout: int = 30) -> dict:
        url = f"{self.base_url}{path}"

        with urllib.request.urlopen(url, timeout=timeout) as response:
            raw = response.read().decode("utf-8")
            return json.loads(raw)

    def health(self) -> OllamaResult:
        try:
            data = self._get_json("/api/tags")
            models = data.get("models", [])
            names = [m.get("name") for m in models]

            result = OllamaResult(
                status="success",
                model=None,
                prompt=None,
                response=f"Ollama reachable. Models: {names}",
            )

        except Exception as exc:
            result = OllamaResult(
                status="error",
                model=None,
                prompt=None,
                response=None,
                error=str(exc),
            )

        self._log(result)
        return result

    def list_models(self) -> OllamaResult:
        try:
            data = self._get_json("/api/tags")
            models = data.get("models", [])
            names = [m.get("name") for m in models]

            result = OllamaResult(
                status="success",
                model=None,
                prompt=None,
                response=json.dumps(names, ensure_ascii=False),
            )

        except Exception as exc:
            result = OllamaResult(
                status="error",
                model=None,
                prompt=None,
                response=None,
                error=str(exc),
            )

        self._log(result)
        return result

    def generate(self, prompt: str, model: str | None = None, timeout: int = 240) -> OllamaResult:
        selected_model = model or self.default_model

        try:
            data = self._post_json(
                "/api/generate",
                {
                    "model": selected_model,
                    "prompt": prompt,
                    "stream": False,
                },
                timeout=timeout,
            )

            result = OllamaResult(
                status="success",
                model=selected_model,
                prompt=prompt,
                response=data.get("response", ""),
            )

        except urllib.error.HTTPError as exc:
            result = OllamaResult(
                status="error",
                model=selected_model,
                prompt=prompt,
                response=None,
                error=f"HTTP error: {exc.code} {exc.reason}",
            )

        except Exception as exc:
            result = OllamaResult(
                status="error",
                model=selected_model,
                prompt=prompt,
                response=None,
                error=str(exc),
            )

        self._log(result)
        return result


if __name__ == "__main__":
    client = OllamaClient()

    print("=== HEALTH ===")
    health = client.health()
    print(health)

    print("\n=== MODELS ===")
    models = client.list_models()
    print(models)

    print("\n=== GENERATE TEST ===")
    result = client.generate(
        prompt="Write a minimal Python function that adds two numbers. Return code only.",
        timeout=240,
    )

    print("STATUS:", result.status)
    print("MODEL:", result.model)

    if result.error:
        print("ERROR:", result.error)

    if result.response:
        print("RESPONSE:")
        print(result.response[:2000])
