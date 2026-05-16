from __future__ import annotations

from agents.base import BaseAgent, AgentResult


class MemoryAgent(BaseAgent):
    name = "memory_agent"
    role = "Persistent task, project, decision, finding, workflow, and report memory."
    spec_path = "agents/specs/memory_agent.md"

    def run(self, *args, **kwargs) -> AgentResult:
        return AgentResult(
            status="not_implemented",
            reason="Memory Agent skeleton exists. Implementation pending.",
            data={
                "agent": self.name,
                "role": self.role,
                "spec": self.spec_path,
            },
        )
