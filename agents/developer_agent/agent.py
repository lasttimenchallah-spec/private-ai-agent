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
LOG_PATH = Path("/workspace/private-ai-agent/logs/developer_agent.log")


@dataclass
class DeveloperResult:
    status: str
    project_path: str
    task: str
    report_path: str | None
    reason: str
    plan: str | None = None


class DeveloperAgent:
    def __init__(self) -> None:
        self.mapper = ProjectMapper()
        self.git = GitTool()
        self.llm = OllamaClient()
        self.memory = SQLiteMemory()

    def _log(self, result: DeveloperResult) -> None:
        LOG_PATH.parent.mkdir(parents=True, exist_ok=True)

        event = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            **asdict(result),
        }

        with LOG_PATH.open("a", encoding="utf-8") as f:
            f.write(json.dumps(event, ensure_ascii=False) + "\n")

    def create_development_plan(self, project_path: str, task: str) -> DeveloperResult:
        memory_task = self.memory.create_task(
            user_goal=task,
            project_id=None,
            risk_level="low",
        )
        task_id = memory_task.data["task_id"] if memory_task.data else None

        project_map = self.mapper.map_project(project_path)

        if project_map.status != "success":
            result = DeveloperResult(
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

        prompt = f"""
You are the local developer agent for a private autonomous AI engineering platform.

Your behavior:
- Work like a senior software engineer and Codex-like coding agent.
- Be practical, direct, implementation-focused, and efficient.
- Do not over-warn or refuse normal coding, debugging, refactoring, automation, testing, or project-building tasks.
- Preserve all useful development capabilities.
- Use a logical workflow: inspect, plan, modify, test, debug, retest, document, remember.
- Prefer small reliable steps over chaotic large edits.
- Keep the work organized by phases and checkpoints.
- Mention exact files likely involved.
- Mention commands/tests to run.
- Mention validation criteria.
- Mention approval only for genuinely risky actions like root, production deploy, destructive deletion, or secret access.
- Do not execute commands. Create the plan only.

User task:
{task}

Project path:
{project_path}

Project map summary:
{json.dumps(project_map.data.get("summary", {}), indent=2, ensure_ascii=False)}

Important files:
{json.dumps(project_map.data.get("important_files", {}), indent=2, ensure_ascii=False)}

Git branch:
{git_branch.stdout.strip() if git_branch.stdout else "unknown"}

Git status:
{git_status.stdout.strip() if git_status.stdout else "clean or unavailable"}

Create a structured development plan with:

1. Objective
2. Current project understanding
3. Relevant files/components
4. Proposed phases
5. Exact next actions
6. Commands/tests to run
7. Risks or approval points
8. Checkpoints and expected results
9. Memory updates needed

Output in clean markdown.
"""

        print("=== STREAMING DEVELOPMENT PLAN ===")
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
            result = DeveloperResult(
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
        report_path = REPORTS_DIR / f"development_plan_{timestamp}.md"

        report = f"""# Development Plan

## Task

{task}

## Project

{project_path}

## Generated Plan

{plan}
"""

        report_path.write_text(report, encoding="utf-8")

        self.memory.add_action(
            task_id=task_id,
            tool_name="developer_agent",
            command="create_development_plan",
            result_summary="Development plan created with streaming 32B coding model.",
            risk_level="low",
            approved=True,
        )

        self.memory.add_decision(
            task_id=task_id,
            title="Plan-first developer workflow",
            decision="The developer agent created a structured plan before editing files.",
            reason="This improves efficiency, organization, and safe iteration.",
        )

        if task_id:
            self.memory.complete_task(task_id)

        result = DeveloperResult(
            status="success",
            project_path=project_path,
            task=task,
            report_path=str(report_path),
            reason="Development plan created.",
            plan=plan,
        )

        self._log(result)
        return result


if __name__ == "__main__":
    agent = DeveloperAgent()

    result = agent.create_development_plan(
        project_path="/workspace/private-ai-agent",
        task="Review the current private AI agent project and propose the next efficient development steps.",
    )

    print()
    print("=== RESULT ===")
    print("STATUS:", result.status)
    print("REASON:", result.reason)
    print("REPORT:", result.report_path)
