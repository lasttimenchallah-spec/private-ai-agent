from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from orchestrator.model_providers.ollama_provider import OllamaProvider
from orchestrator.model_providers.openai_compatible_provider import OpenAICompatibleProvider
from orchestrator.model_providers.vllm_provider import VLLMProvider
from orchestrator.model_providers.llama_cpp_provider import LlamaCppProvider
from orchestrator.model_providers.transformers_provider import TransformersProvider


AGENT_HOME = Path("/workspace/private-ai-agent")
MODEL_REGISTRY_PATH = AGENT_HOME / "config" / "model_registry.yaml"
AGENT_MODEL_MAP_PATH = AGENT_HOME / "config" / "agent_model_map.yaml"


@dataclass
class ModelRoute:
    selection_mode: str
    agent_name: str
    profile_name: str
    fallback_profile_name: str
    provider: str
    backend_type: str
    model: str
    endpoint: str
    stream: bool
    context_window: int | None
    options: dict[str, Any]
    source: str


class ModelRouter:
    def __init__(
        self,
        registry_path: Path = MODEL_REGISTRY_PATH,
        agent_map_path: Path = AGENT_MODEL_MAP_PATH,
    ) -> None:
        self.registry_path = registry_path
        self.agent_map_path = agent_map_path
        self.registry = self._load_yaml(registry_path).get("model_registry", {})
        self.agent_map = self._load_yaml(agent_map_path).get("agent_model_map", {})

        self.providers = {
            "ollama": OllamaProvider(),
            "openai_compatible": OpenAICompatibleProvider(),
            "vllm": VLLMProvider(),
            "llama_cpp": LlamaCppProvider(),
            "transformers": TransformersProvider(),
        }

    def _load_yaml(self, path: Path) -> dict:
        if not path.exists():
            raise FileNotFoundError(f"Missing config file: {path}")

        with path.open("r", encoding="utf-8") as f:
            return yaml.safe_load(f) or {}

    def list_profiles(self) -> dict[str, dict]:
        return self.registry.get("profiles", {}) or {}

    def list_runtime_models(self) -> dict[str, list[str]]:
        result: dict[str, list[str]] = {}

        for profile_name, profile in self.list_profiles().items():
            if not profile.get("enabled", False):
                continue

            backend_type = profile.get("backend_type")
            endpoint = profile.get("endpoint", "")

            provider = self.providers.get(backend_type)

            if not provider or not endpoint or endpoint == "unset":
                continue

            result[profile_name] = provider.list_models(endpoint)

        return result

    def get_profile(self, profile_name: str) -> tuple[str, dict]:
        profiles = self.list_profiles()

        if profile_name in profiles:
            return profile_name, profiles[profile_name]

        fallback = self.registry.get("fallback_profile") or self.registry.get("default_profile")
        return fallback, profiles[fallback]

    def _profile_to_route(
        self,
        agent_name: str,
        profile_name: str,
        fallback_profile: str,
        selection_mode: str,
        source: str,
    ) -> ModelRoute:
        selected_profile_name, profile = self.get_profile(profile_name)

        if (
            not profile.get("enabled", True)
            or profile.get("model") == "unset"
            or profile.get("backend_type") == "unset"
        ):
            selected_profile_name, profile = self.get_profile(fallback_profile)

        return ModelRoute(
            selection_mode=selection_mode,
            agent_name=agent_name,
            profile_name=selected_profile_name,
            fallback_profile_name=fallback_profile,
            provider=profile.get("provider", ""),
            backend_type=profile.get("backend_type", ""),
            model=profile.get("model", ""),
            endpoint=profile.get("endpoint", ""),
            stream=bool(profile.get("stream", False)),
            context_window=profile.get("context_window"),
            options=profile.get("options", {}) or {},
            source=source,
        )

    def route_auto(self, agent_name: str) -> ModelRoute:
        default_route = self.agent_map.get("default", {})
        agent_route = self.agent_map.get(agent_name, default_route)

        primary_profile = agent_route.get(
            "primary_profile",
            self.registry.get("default_profile"),
        )

        fallback_profile = agent_route.get(
            "fallback_profile",
            self.registry.get("fallback_profile"),
        )

        return self._profile_to_route(
            agent_name=agent_name,
            profile_name=primary_profile,
            fallback_profile=fallback_profile,
            selection_mode="auto",
            source="agent_model_map",
        )

    def choose_selection_mode(self) -> str:
        print()
        print("=== MODEL SELECTION MODE ===")
        print("1. auto   - use configured model routing")
        print("2. manual - choose profile/model yourself")
        choice = input("Choose mode [1/2]: ").strip()

        if choice == "1":
            return "auto"

        if choice == "2":
            return "manual"

        print("Invalid mode. Defaulting to auto.")
        return "auto"

    def route_manual(self, agent_name: str) -> ModelRoute:
        profiles = self.list_profiles()
        profile_names = list(profiles.keys())

        print()
        print("=== MANUAL MODEL SELECTION ===")
        print("Configured profiles:")
        print()

        for idx, profile_name in enumerate(profile_names, start=1):
            profile = profiles[profile_name]
            print(
                f"{idx}. {profile_name} | "
                f"provider={profile.get('provider')} | "
                f"backend={profile.get('backend_type')} | "
                f"model={profile.get('model')} | "
                f"enabled={profile.get('enabled', True)}"
            )

        choice_raw = input("\\nEnter profile number: ").strip()

        try:
            choice = int(choice_raw)
        except ValueError:
            print("Invalid choice. Falling back to auto.")
            return self.route_auto(agent_name)

        if not (1 <= choice <= len(profile_names)):
            print("Choice out of range. Falling back to auto.")
            return self.route_auto(agent_name)

        profile_name = profile_names[choice - 1]

        return self._profile_to_route(
            agent_name=agent_name,
            profile_name=profile_name,
            fallback_profile=self.registry.get("fallback_profile", ""),
            selection_mode="manual",
            source="manual_profile",
        )

    def route_for_agent(self, agent_name: str, selection_mode: str | None = None) -> ModelRoute:
        mode = selection_mode or self.choose_selection_mode()

        if mode == "manual":
            return self.route_manual(agent_name)

        return self.route_auto(agent_name)


if __name__ == "__main__":
    router = ModelRouter()

    print("=== MODEL PROFILES ===")
    for name, profile in router.list_profiles().items():
        print(
            f"- {name}: provider={profile.get('provider')} "
            f"backend={profile.get('backend_type')} "
            f"model={profile.get('model')} "
            f"enabled={profile.get('enabled', True)}"
        )

    print()
    print("=== RUNTIME MODELS ===")
    runtime_models = router.list_runtime_models()

    if runtime_models:
        for profile_name, models in runtime_models.items():
            print(f"- {profile_name}: {models}")
    else:
        print("No runtime models detected or enabled endpoints unavailable.")

    print()
    print("=== AUTO ROUTES ===")
    for agent in sorted(router.agent_map.keys()):
        route = router.route_for_agent(agent, selection_mode="auto")
        print(
            f"{agent}: profile={route.profile_name}, "
            f"provider={route.provider}, backend={route.backend_type}, "
            f"model={route.model}, stream={route.stream}, "
            f"fallback={route.fallback_profile_name}"
        )
