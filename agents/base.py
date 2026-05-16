from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class AgentResult:
    status: str
    reason: str
    data: dict[str, Any] = field(default_factory=dict)


class BaseAgent:
    name: str = "base_agent"
    role: str = "base"

    def describe(self) -> dict[str, str]:
        return {
            "name": self.name,
            "role": self.role,
        }

    def run(self, *args: Any, **kwargs: Any) -> AgentResult:
        return AgentResult(
            status="not_implemented",
            reason=f"{self.name} has no run implementation yet.",
            data={
                "agent": self.name,
                "timestamp": utc_now(),
            },
        )
