from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Generator


OLLAMA_BASE_URL = "http://localhost:11434"

MODEL_PROFILES = {
    "fast": {
        "model": "qwen2.5-coder:7b",
        "options": {
            "num_ctx": 4096,
            "num_predict": 1024,
        },
    },
    "balanced": {
        "model": "qwen2.5-coder:32b",
        "options": {
            "num_ctx": 4096,
            "num_predict": 2048,
        },
    },
    "deep": {
        "model": "qwen2.5-coder:32b",
        "options": {
            "num_ctx": 8192,
            "num_predict": 4096,
        },
    },
}

DEFAULT_PROFILE = "balanced"
FALLBACK_PROFILE = "fast"

LOG_PATH = Path("/workspace/private-ai-agent/logs/model_calls.log")


@dataclass
class OllamaResult:
    status: str
    model: str | None
    prompt: str | None
    response: str | None
    error: str | None = None


class OllamaClient:
    def __init__(self, base_url: str = OLLAMA_BASE_URL) -> None:
        self.base_url = base_url.rstrip("/")

    def _log(self, result: OllamaResult) -> None:
        LOG_PATH.parent.mkdir(parents=True, exist_ok=True)

        event = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            **asdict(result),
        }

        with LOG_PATH.open("a", encoding="utf-8") as f:
            f.write(json.dumps(event, ensure_ascii=False) + "\n")

    def _get_json(self, path: str, timeout: int = 30) -> dict:
        url = f"{self.base_url}{path}"

        with urllib.request.urlopen(url, timeout=timeout) as response:
            raw = response.read().decode("utf-8")
            return json.loads(raw)

    def _post_json(self, path: str, payload: dict, timeout: int = 600) -> dict:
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

    def _post_stream(self, path: str, payload: dict, timeout: int = 1200) -> Generator[dict, None, None]:
        url = f"{self.base_url}{path}"
        data = json.dumps(payload).encode("utf-8")

        request = urllib.request.Request(
            url,
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        with urllib.request.urlopen(request, timeout=timeout) as response:
            for line in response:
                if not line:
                    continue

                decoded = line.decode("utf-8").strip()

                if not decoded:
                    continue

                yield json.loads(decoded)

    def _profile(self, profile: str | None) -> dict:
        selected = profile or DEFAULT_PROFILE

        if selected not in MODEL_PROFILES:
            selected = DEFAULT_PROFILE

        return MODEL_PROFILES[selected]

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

    def generate(
        self,
        prompt: str,
        profile: str | None = None,
        model: str | None = None,
        options: dict | None = None,
        timeout: int = 600,
        use_fallback: bool = True,
    ) -> OllamaResult:
        profile_data = self._profile(profile)
        selected_model = model or profile_data["model"]

        final_options = dict(profile_data["options"])

        if options:
            final_options.update(options)

        result = self._generate_once(
            prompt=prompt,
            model=selected_model,
            options=final_options,
            timeout=timeout,
        )

        if result.status == "success":
            return result

        if use_fallback:
            fallback = self._profile(FALLBACK_PROFILE)

            if selected_model != fallback["model"]:
                fallback_result = self._generate_once(
                    prompt=prompt,
                    model=fallback["model"],
                    options=fallback["options"],
                    timeout=timeout,
                )

                if fallback_result.status == "success":
                    fallback_result.response = (
                        f"[Fallback used: {fallback['model']}]\n\n"
                        f"{fallback_result.response}"
                    )
                    return fallback_result

        return result

    def _generate_once(
        self,
        prompt: str,
        model: str,
        options: dict,
        timeout: int,
    ) -> OllamaResult:
        try:
            data = self._post_json(
                "/api/generate",
                {
                    "model": model,
                    "prompt": prompt,
                    "stream": False,
                    "options": options,
                },
                timeout=timeout,
            )

            result = OllamaResult(
                status="success",
                model=model,
                prompt=prompt,
                response=data.get("response", ""),
            )

        except urllib.error.HTTPError as exc:
            result = OllamaResult(
                status="error",
                model=model,
                prompt=prompt,
                response=None,
                error=f"HTTP error: {exc.code} {exc.reason}",
            )

        except Exception as exc:
            result = OllamaResult(
                status="error",
                model=model,
                prompt=prompt,
                response=None,
                error=str(exc),
            )

        self._log(result)
        return result

    def generate_stream(
        self,
        prompt: str,
        profile: str | None = "deep",
        model: str | None = None,
        options: dict | None = None,
        timeout: int = 1200,
        print_live: bool = True,
    ) -> OllamaResult:
        profile_data = self._profile(profile)
        selected_model = model or profile_data["model"]

        final_options = dict(profile_data["options"])

        if options:
            final_options.update(options)

        full_response = []

        try:
            for chunk in self._post_stream(
                "/api/generate",
                {
                    "model": selected_model,
                    "prompt": prompt,
                    "stream": True,
                    "options": final_options,
                },
                timeout=timeout,
            ):
                text = chunk.get("response", "")

                if text:
                    full_response.append(text)

                    if print_live:
                        print(text, end="", flush=True)

                if chunk.get("done") is True:
                    break

            if print_live:
                print()

            result = OllamaResult(
                status="success",
                model=selected_model,
                prompt=prompt,
                response="".join(full_response),
            )

        except Exception as exc:
            result = OllamaResult(
                status="error",
                model=selected_model,
                prompt=prompt,
                response="".join(full_response) if full_response else None,
                error=str(exc),
            )

        self._log(result)
        return result


if __name__ == "__main__":
    client = OllamaClient()

    print("=== HEALTH ===")
    print(client.health())

    print("\n=== MODELS ===")
    print(client.list_models())

    print("\n=== STREAM TEST ===")
    result = client.generate_stream(
        prompt="Create a concise development workflow for a Codex-like local developer agent. Return clear numbered steps.",
        profile="deep",
        options={
            "num_ctx": 8192,
            "num_predict": 1024,
        },
        print_live=True,
    )

    print("\nSTATUS:", result.status)
    print("MODEL:", result.model)

    if result.error:
        print("ERROR:", result.error)
