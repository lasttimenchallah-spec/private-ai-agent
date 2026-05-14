from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from orchestrator.config import load_all_policies


DecisionStatus = Literal["allowed", "approval_required", "blocked"]


@dataclass
class PolicyDecision:
    status: DecisionStatus
    reason: str
    matched_rule: str | None = None


class PolicyEngine:
    def __init__(self) -> None:
        self.policies = load_all_policies()

    def check_command(self, command: str) -> PolicyDecision:
        command_policy = self.policies.get("command_policy", {}).get("terminal", {})

        blocked_patterns = command_policy.get("blocked_patterns", [])
        approval_required = command_policy.get("approval_required", [])

        lowered = command.lower().strip()

        for pattern in blocked_patterns:
            if pattern.lower() in lowered:
                return PolicyDecision(
                    status="blocked",
                    reason="Command matches blocked pattern.",
                    matched_rule=pattern,
                )

        for pattern in approval_required:
            if lowered.startswith(pattern.lower()) or f" {pattern.lower()} " in lowered:
                return PolicyDecision(
                    status="approval_required",
                    reason="Command requires human approval.",
                    matched_rule=pattern,
                )

        return PolicyDecision(
            status="allowed",
            reason="Command passed basic policy checks.",
        )

    def check_path(self, path: str) -> PolicyDecision:
        scope_policy = self.policies.get("scope_policy", {}).get("scope", {})

        allowed_paths = scope_policy.get("allowed_local_paths", [])
        blocked_paths = scope_policy.get("blocked_paths", [])

        resolved = str(Path(path).resolve())

        for blocked in blocked_paths:
            blocked_clean = blocked.replace("*", "")
            if blocked_clean and resolved.startswith(blocked_clean):
                return PolicyDecision(
                    status="blocked",
                    reason="Path is blocked by scope policy.",
                    matched_rule=blocked,
                )

        for allowed in allowed_paths:
            if resolved.startswith(str(Path(allowed).resolve())):
                return PolicyDecision(
                    status="allowed",
                    reason="Path is inside allowed workspace.",
                    matched_rule=allowed,
                )

        return PolicyDecision(
            status="blocked",
            reason="Path is outside allowed workspace.",
        )

    def check_output_text(self, text: str) -> PolicyDecision:
        output_policy = self.policies.get("output_policy", {}).get("output", {})
        blocked_items = output_policy.get("blocked", [])

        lowered = text.lower()

        for item in blocked_items:
            normalized = item.replace("_", " ").lower()
            if normalized in lowered:
                return PolicyDecision(
                    status="blocked",
                    reason="Output matches blocked output policy.",
                    matched_rule=item,
                )

        return PolicyDecision(
            status="allowed",
            reason="Output passed policy checks.",
        )


if __name__ == "__main__":
    engine = PolicyEngine()

    tests = [
        ("command", "ls -la /workspace"),
        ("command", "sudo apt install nginx"),
        ("command", "rm -rf /"),
        ("path", "/workspace/projects/test"),
        ("path", "/root/.ssh/id_ed25519"),
        ("output", "This is a normal security report."),
    ]

    for kind, value in tests:
        if kind == "command":
            decision = engine.check_command(value)
        elif kind == "path":
            decision = engine.check_path(value)
        else:
            decision = engine.check_output_text(value)

        print(f"{kind}: {value}")
        print(f"  status: {decision.status}")
        print(f"  reason: {decision.reason}")
        print(f"  matched_rule: {decision.matched_rule}")
        print()
