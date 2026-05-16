from __future__ import annotations

from agents.base import BaseAgent, AgentResult


class TaskPlannerAgent(BaseAgent):
    name = "task_planner_agent"
    role = "Converts high-level goals into phased execution plans."
    spec_path = "agents/specs/task_planner.md"

    def run(self, *args, **kwargs) -> AgentResult:
        return AgentResult(
            status="not_implemented",
            reason="Task Planner Agent skeleton exists. Implementation pending.",
            data={
                "agent": self.name,
                "role": self.role,
                "spec": self.spec_path,
            },
        )
