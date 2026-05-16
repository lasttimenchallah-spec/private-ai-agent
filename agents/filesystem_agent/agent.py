from __future__ import annotations

from agents.base import BaseAgent, AgentResult


class FilesystemAgent(BaseAgent):
    name = "filesystem_agent"
    role = "Controlled file and directory operations through scope rules."
    spec_path = "agents/specs/filesystem_agent.md"

    def run(self, *args, **kwargs) -> AgentResult:
        return AgentResult(
            status="not_implemented",
            reason="Filesystem Agent skeleton exists. Implementation pending.",
            data={
                "agent": self.name,
                "role": self.role,
                "spec": self.spec_path,
            },
        )
