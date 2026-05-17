from __future__ import annotations

import json
import os
import urllib.request
import urllib.error

from orchestrator.model_providers.base_provider import (
    BaseModelProvider,
    ModelRequest,
    ModelResponse,
)


class OpenAICompatibleProvider(BaseModelProvider):
    provider_name = "openai_compatible"

    def list_models(self, endpoint: str) -> list[str]:
        base_url = endpoint.rstrip("/")

        try:
            req = urllib.request.Request(f"{base_url}/models", method="GET")
            api_key = os.environ.get("MODEL_API_KEY")

            if api_key:
                req.add_header("Authorization", f"Bearer {api_key}")

            with urllib.request.urlopen(req, timeout=10) as response:
                data = json.loads(response.read().decode("utf-8"))

            models = data.get("data", [])
            return [item.get("id", "") for item in models if item.get("id")]

        except Exception:
            return []

    def generate(self, request: ModelRequest) -> ModelResponse:
        base_url = request.endpoint.rstrip("/")
        api_key = os.environ.get("MODEL_API_KEY")

        payload = {
            "model": request.model,
            "messages": [
                {"role": "user", "content": request.prompt}
            ],
            "stream": False,
        }

        if "max_tokens" in request.options:
            payload["max_tokens"] = request.options["max_tokens"]

        if "temperature" in request.options:
            payload["temperature"] = request.options["temperature"]

        try:
            req = urllib.request.Request(
                f"{base_url}/chat/completions",
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )

            if api_key:
                req.add_header("Authorization", f"Bearer {api_key}")

            with urllib.request.urlopen(req, timeout=600) as response:
                data = json.loads(response.read().decode("utf-8"))

            content = (
                data.get("choices", [{}])[0]
                .get("message", {})
                .get("content", "")
            )

            return ModelResponse(
                status="success",
                provider=self.provider_name,
                model=request.model,
                response=content,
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
