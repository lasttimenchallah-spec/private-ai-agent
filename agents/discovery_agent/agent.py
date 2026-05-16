from __future__ import annotations

from agents.base import BaseAgent, AgentResult


class DiscoveryAgent(BaseAgent):
    name = "discovery_agent"
    role = "Analyzes pages/projects to identify elements, forms, routes, states, and next actions."
    spec_path = "agents/specs/discovery_agent.md"

    def run(self, *args, **kwargs) -> AgentResult:
        return AgentResult(
            status="not_implemented",
            reason="Discovery Agent skeleton exists. Implementation pending.",
            data={
                "agent": self.name,
                "role": self.role,
                "spec": self.spec_path,
            },
        )
