from __future__ import annotations

from agents.base import BaseAgent, AgentResult


class ApprovalAgent(BaseAgent):
    name = "approval_agent"
    role = "Human approval requests, approval tokens, expiration, audit trail."
    spec_path = "agents/specs/approval_agent.md"

    def run(self, *args, **kwargs) -> AgentResult:
        return AgentResult(
            status="not_implemented",
            reason="Approval Agent skeleton exists. Implementation pending.",
            data={
                "agent": self.name,
                "role": self.role,
                "spec": self.spec_path,
            },
        )
