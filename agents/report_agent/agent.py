from __future__ import annotations

from agents.base import BaseAgent, AgentResult


class ReportAgent(BaseAgent):
    name = "report_agent"
    role = "Development, security, automation, infrastructure, research, and final reports."
    spec_path = "agents/specs/report_agent.md"

    def run(self, *args, **kwargs) -> AgentResult:
        return AgentResult(
            status="not_implemented",
            reason="Report Agent skeleton exists. Implementation pending.",
            data={
                "agent": self.name,
                "role": self.role,
                "spec": self.spec_path,
            },
        )
