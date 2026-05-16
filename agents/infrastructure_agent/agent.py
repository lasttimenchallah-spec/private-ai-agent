from __future__ import annotations

from agents.base import BaseAgent, AgentResult


class InfrastructureAgent(BaseAgent):
    name = "infrastructure_agent"
    role = "Provider-agnostic environment, GPU, Docker, services, logs, backups, deployment prep."
    spec_path = "agents/specs/infrastructure_agent.md"

    def run(self, *args, **kwargs) -> AgentResult:
        return AgentResult(
            status="not_implemented",
            reason="Infrastructure Agent skeleton exists. Implementation pending.",
            data={
                "agent": self.name,
                "role": self.role,
                "spec": self.spec_path,
            },
        )
