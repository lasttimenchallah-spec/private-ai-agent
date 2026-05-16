from __future__ import annotations

import json
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from pathlib import Path

from agents.developer_agent.project_mapper import ProjectMapper
from tools.git.git_tool import GitTool
from tools.llm.ollama_client import OllamaClient
from tools.memory.sqlite_memory import SQLiteMemory


REPORTS_DIR = Path("/workspace/private-ai-agent/reports/development")
LOG_PATH = Path("/workspace/private-ai-agent/logs/task_planner.log")


@dataclass
class TaskPlanResult:
    status: str
    project_path: str
    task: str
    report_path: str | None
    reason: str
    plan: str | None = None


class TaskPlanner:
    def __init__(self) -> None:
        self.mapper = ProjectMapper()
        self.git = GitTool()
        self.llm = OllamaClient()
        self.memory = SQLiteMemory()

    def _log(self, result: TaskPlanResult) -> None:
        LOG_PATH.parent.mkdir(parents=True, exist_ok=True)

        event = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            **asdict(result),
        }

        with LOG_PATH.open("a", encoding="utf-8") as f:
            f.write(json.dumps(event, ensure_ascii=False) + "\n")

    def create_task_breakdown(self, project_path: str, task: str) -> TaskPlanResult:
        memory_task = self.memory.create_task(
            user_goal=f"Task breakdown: {task}",
            project_id=None,
            risk_level="low",
        )
        task_id = memory_task.data["task_id"] if memory_task.data else None

        project_map = self.mapper.map_project(project_path)

        if project_map.status != "success":
            result = TaskPlanResult(
                status="error",
                project_path=project_path,
                task=task,
                report_path=None,
                reason=f"Project mapping failed: {project_map.reason}",
            )
            self._log(result)
            return result

        git_status = self.git.status(project_path)
        git_branch = self.git.current_branch(project_path)
        git_log = self.git.recent_commits(project_path)

        prompt = f"""
You are the execution planner for a private Codex-like local developer agent.

Mission:
Convert a high-level task into an efficient, organized, executable work plan.

Behavior:
- Be practical and implementation-focused.
- Avoid unnecessary warnings for normal software development.
- Preserve useful coding, automation, debugging, testing, and refactoring capabilities.
- Work in logical phases.
- Prefer minimal necessary changes.
- Require validation after meaningful changes.
- Include Git checkpoints.
- Include memory/project-map updates.
- Do not execute anything.
- Do not write code yet.
- Produce the task breakdown only.

User task:
{task}

Project path:
{project_path}

Project summary:
{json.dumps(project_map.data.get("summary", {}), indent=2, ensure_ascii=False)}

Important files:
{json.dumps(project_map.data.get("important_files", {}), indent=2, ensure_ascii=False)}

Current Git branch:
{git_branch.stdout.strip() if git_branch.stdout else "unknown"}

Current Git status:
{git_status.stdout.strip() if git_status.stdout else "clean or unavailable"}

Recent commits:
{git_log.stdout.strip() if git_log.stdout else "none or unavailable"}

Output format:

# Task Breakdown

## 1. Objective

## 2. Current Context

## 3. Relevant Components and Files

## 4. Work Phases

For each phase include:
- Goal
- Actions
- Files likely touched
- Commands/tests
- Validation checkpoint
- Expected result

## 5. Execution Order

## 6. Git Checkpoints

## 7. Memory Updates

## 8. Approval Points

Only mention approval for genuinely risky operations such as root commands, production deployment, destructive deletion, database migration, secret access, or high-risk security testing.

## 9. Definition of Done
"""

        print("=== STREAMING TASK BREAKDOWN ===")

        llm_result = self.llm.generate_stream(
            prompt=prompt,
            profile="deep",
            options={
                "num_ctx": 8192,
                "num_predict": 4096,
            },
            timeout=1200,
            print_live=True,
        )

        if llm_result.status != "success":
            result = TaskPlanResult(
                status="error",
                project_path=project_path,
                task=task,
                report_path=None,
                reason=f"LLM failed: {llm_result.error}",
                plan=llm_result.response,
            )
            self._log(result)
            return result

        plan = llm_result.response or ""

        REPORTS_DIR.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        report_path = REPORTS_DIR / f"task_breakdown_{timestamp}.md"

        report = f"""# Task Breakdown Report

## Task

{task}

## Project

{project_path}

## Generated Breakdown

{plan}
"""

        report_path.write_text(report, encoding="utf-8")

        self.memory.add_action(
            task_id=task_id,
            tool_name="task_planner",
            command="create_task_breakdown",
            result_summary="Structured task breakdown created.",
            risk_level="low",
            approved=True,
        )

        self.memory.add_decision(
            task_id=task_id,
            title="Structured task breakdown created",
            decision="The agent decomposed the task into phases, checkpoints, tests, and memory updates before execution.",
            reason="This improves efficiency and prevents chaotic edits.",
        )

        if task_id:
            self.memory.complete_task(task_id)

        result = TaskPlanResult(
            status="success",
            project_path=project_path,
            task=task,
            report_path=str(report_path),
            reason="Task breakdown created.",
            plan=plan,
        )

        self._log(result)
        return result


if __name__ == "__main__":
    planner = TaskPlanner()

    result = planner.create_task_breakdown(
        project_path="/workspace/private-ai-agent",
        task="Create the next efficient development plan for the private AI agent platform.",
    )

    print()
    print("=== RESULT ===")
    print("STATUS:", result.status)
    print("REASON:", result.reason)
    print("REPORT:", result.report_path)
