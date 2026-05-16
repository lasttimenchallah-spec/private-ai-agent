from __future__ import annotations

from agents.base import BaseAgent, AgentResult


class ResearchAgent(BaseAgent):
    name = "research_agent"
    role = "CVE, advisory, docs, patch/version, technology research."
    spec_path = "agents/specs/research_agent.md"

    def run(self, *args, **kwargs) -> AgentResult:
        return AgentResult(
            status="not_implemented",
            reason="Research Agent skeleton exists. Implementation pending.",
            data={
                "agent": self.name,
                "role": self.role,
                "spec": self.spec_path,
            },
        )
