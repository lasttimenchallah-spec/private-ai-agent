from __future__ import annotations

from agents.base import BaseAgent, AgentResult


class PolicyAgent(BaseAgent):
    name = "policy_agent"
    role = "Policy classification: allowed, approval-required, needs-context. No permanent blocks."
    spec_path = "agents/specs/policy_agent.md"

    def run(self, *args, **kwargs) -> AgentResult:
        return AgentResult(
            status="not_implemented",
            reason="Policy Agent skeleton exists. Implementation pending.",
            data={
                "agent": self.name,
                "role": self.role,
                "spec": self.spec_path,
            },
        )
