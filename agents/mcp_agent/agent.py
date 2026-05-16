from __future__ import annotations

from agents.base import BaseAgent, AgentResult


class McpAgent(BaseAgent):
    name = "mcp_agent"
    role = "MCP tool integration through policy classification, approval routing, and audit logging."
    spec_path = "agents/specs/mcp_agent.md"

    def run(self, *args, **kwargs) -> AgentResult:
        return AgentResult(
            status="not_implemented",
            reason="MCP Agent skeleton exists. Implementation pending.",
            data={
                "agent": self.name,
                "role": self.role,
                "spec": self.spec_path,
            },
        )
