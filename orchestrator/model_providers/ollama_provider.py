from __future__ import annotations

import json
import urllib.request
import urllib.error

from orchestrator.model_providers.base_provider import (
    BaseModelProvider,
    ModelRequest,
    ModelResponse,
)


class OllamaProvider(BaseModelProvider):
    provider_name = "ollama"

    def list_models(self, endpoint: str) -> list[str]:
        base_url = endpoint.rstrip("/")

        try:
            with urllib.request.urlopen(f"{base_url}/api/tags", timeout=10) as response:
                data = json.loads(response.read().decode("utf-8"))
                return [
                    item.get("name", "")
                    for item in data.get("models", [])
                    if item.get("name")
                ]
        except Exception:
            return []

    def generate(self, request: ModelRequest) -> ModelResponse:
        base_url = request.endpoint.rstrip("/")

        payload = {
            "model": request.model,
            "prompt": request.prompt,
            "stream": False,
            "options": request.options,
        }

        try:
            req = urllib.request.Request(
                f"{base_url}/api/generate",
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )

            with urllib.request.urlopen(req, timeout=600) as response:
                data = json.loads(response.read().decode("utf-8"))

            return ModelResponse(
                status="success",
                provider=self.provider_name,
                model=request.model,
                response=data.get("response", ""),
            )

        except urllib.error.HTTPError as exc:
            return ModelResponse(
                status="error",
                provider=self.provider_name,
                model=request.model,
                error=f"HTTP error: {exc.code} {exc.reason}",
            )

        except Exception as exc:
            return ModelResponse(
                status="error",
                provider=self.provider_name,
                model=request.model,
                error=str(exc),
            )
