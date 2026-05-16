from __future__ import annotations

from agents.base import BaseAgent, AgentResult


class TerminalAgent(BaseAgent):
    name = "terminal_agent"
    role = "Controlled CLI execution through command policy."
    spec_path = "agents/specs/terminal_agent.md"

    def run(self, *args, **kwargs) -> AgentResult:
        return AgentResult(
            status="not_implemented",
            reason="Terminal Agent skeleton exists. Implementation pending.",
            data={
                "agent": self.name,
                "role": self.role,
                "spec": self.spec_path,
            },
        )
