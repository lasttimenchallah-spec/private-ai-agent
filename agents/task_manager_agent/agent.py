from __future__ import annotations

from agents.base import BaseAgent, AgentResult


class TaskManagerAgent(BaseAgent):
    name = "task_manager_agent"
    role = "Top-level orchestration, task lifecycle, routing, status tracking, checkpoints."
    spec_path = "agents/specs/task_manager.md"

    def run(self, *args, **kwargs) -> AgentResult:
        return AgentResult(
            status="not_implemented",
            reason="Task Manager Agent skeleton exists. Implementation pending.",
            data={
                "agent": self.name,
                "role": self.role,
                "spec": self.spec_path,
            },
        )
