from __future__ import annotations

import argparse
import json
import os
import traceback
import uuid
from dataclasses import asdict, dataclass, field, is_dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from orchestrator.model_router import ModelRouter
from orchestrator.policy_engine import PolicyEngine
from orchestrator.subtask_manager import SubtaskManager
from orchestrator.task_planner import TaskPlanner
from orchestrator.workflow_registry import WorkflowRegistry
from tools.git.git_tool import GitTool
from tools.memory.sqlite_memory import SQLiteMemory


PROJECT_ROOT = Path(
    os.environ.get("PRIVATE_AI_AGENT_ROOT", Path(__file__).resolve().parents[1])
).resolve()

LOG_PATH = PROJECT_ROOT / "logs" / "execution_loop.log"
REPORTS_DIR = PROJECT_ROOT / "reports" / "combined"


def utc_now() -> str:
    """Return the current UTC time as text."""
    return datetime.now(timezone.utc).isoformat()


def new_run_id() -> str:
    """Create a unique ID for one execution-loop run."""
    return f"run_{uuid.uuid4().hex[:16]}"


def json_safe(value: Any) -> Any:
    """
    Convert Python objects into JSON-safe values.

    JSON can store text, numbers, lists, and dictionaries.
    It cannot directly store complex Python objects, so we convert them.
    """
    if is_dataclass(value):
        return json_safe(asdict(value))

    if isinstance(value, Path):
        return str(value)

    if isinstance(value, dict):
        return {str(key): json_safe(item) for key, item in value.items()}

    if isinstance(value, (list, tuple, set)):
        return [json_safe(item) for item in value]

    if isinstance(value, (str, int, float, bool)) or value is None:
        return value

    return str(value)


@dataclass
class ExecutionStep:
    """
    One step inside the execution loop.

    Example:
    - scope_check: allowed
    - git_status: success
    - task_breakdown: success
    """

    name: str
    status: str
    reason: str
    data: dict[str, Any] | None = None
    started_at: str = field(default_factory=utc_now)
    finished_at: str | None = None


@dataclass
class ExecutionResult:
    """
    Final result of the safe execution loop.

    This includes current data and placeholders for future large-scale features:
    - subtasks
    - edit pointers
    - context chunks
    - task graph
    """

    run_id: str
    workflow_id: str | None
    task_id: str | None
    task: str
    project_path: str

    status: str
    reason: str
    report_path: str | None

    model_route: dict[str, Any] | None
    planner_report_path: str | None

    steps: list[ExecutionStep]

    subtask_plan_id: str | None = None
    task_graph_id: str | None = None
    root_task_id: str | None = None
    ready_node_ids: list[str] = field(default_factory=list)

    reports: list[str] = field(default_factory=list)
    files_touched: list[str] = field(default_factory=list)

    future_subtask_ids: list[str] = field(default_factory=list)
    future_pointer_records: list[dict[str, Any]] = field(default_factory=list)
    future_context_chunks: list[dict[str, Any]] = field(default_factory=list)
    future_task_graph: dict[str, Any] = field(default_factory=dict)

    validation_status: str = "not_run"

    continuation: dict[str, Any] = field(default_factory=dict)
    extension_points: dict[str, str] = field(default_factory=dict)


class SafeExecutionLoop:
    """
    Safe planning-only execution loop.

    This is the first coordinator that connects:
    - ModelRouter
    - WorkflowRegistry
    - PolicyEngine
    - GitTool
    - TaskPlanner
    - SQLiteMemory
    - Reports
    - Logs

    It does not edit files.
    It does not delete files.
    It does not deploy.
    It does not run destructive commands.

    Future extension points:
    - TaskGraph
    - SubtaskManager
    - ContextManager
    - PointerRegistry
    - ModelRouterAgent
    - Agent-specific workflow managers
    - Agent-specific memory managers
    """

    def __init__(self) -> None:
        self.model_router = ModelRouter()
        self.workflow_registry = WorkflowRegistry()
        self.policy = PolicyEngine()
        self.git = GitTool()
        self.memory = SQLiteMemory()
        self.task_planner = TaskPlanner()
        self.subtask_manager = SubtaskManager()

    def _step(
        self,
        steps: list[ExecutionStep],
        name: str,
        status: str,
        reason: str,
        data: dict[str, Any] | None = None,
    ) -> None:
        """Add one step to the execution history."""
        now = utc_now()

        steps.append(
            ExecutionStep(
                name=name,
                status=status,
                reason=reason,
                data=json_safe(data),
                started_at=now,
                finished_at=now,
            )
        )

    def _append_report(self, reports: list[str], report_path: str | None) -> None:
        """Add a report path only once."""
        if report_path and report_path not in reports:
            reports.append(report_path)

    def _log(self, result: ExecutionResult) -> None:
        """
        Save one JSON line to logs/execution_loop.log.

        JSON lines means one event per line.
        This is easy for tools to read later.
        """
        LOG_PATH.parent.mkdir(parents=True, exist_ok=True)

        event = {
            "timestamp": utc_now(),
            **json_safe(result),
        }

        with LOG_PATH.open("a", encoding="utf-8") as file:
            file.write(json.dumps(event, ensure_ascii=False) + "\n")

    def _save_report(self, result: ExecutionResult) -> str:
        """
        Save execution report as JSON.

        It writes to a temporary file first, then renames it.
        This avoids broken partial reports if writing stops halfway.
        """
        REPORTS_DIR.mkdir(parents=True, exist_ok=True)

        report_path = REPORTS_DIR / f"execution_loop_{result.run_id}.json"
        temp_path = report_path.with_suffix(".json.tmp")

        result.report_path = str(report_path)
        self._append_report(result.reports, result.report_path)

        temp_path.write_text(
            json.dumps(json_safe(result), indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

        temp_path.replace(report_path)

        return str(report_path)

    def _extension_points(self) -> dict[str, str]:
        """
        Future modules that will be connected later.

        We record them now so reports show where the architecture is going,
        without overbuilding Step 24B.
        """
        return {
            "task_graph": "Future module for parent tasks, subtasks, dependencies, and continuation.",
            "subtask_manager": "Future module for splitting large tasks into smaller executable subtasks.",
            "context_manager": "Future module for splitting large context into model-sized packets.",
            "pointer_registry": "Future module for tracking exact files/functions/classes/regions to edit.",
            "model_router_agent": "Future AI middleware that can choose best model per workflow/task/subtask.",
            "agent_workflow_manager": "Future per-agent workflow state manager.",
            "agent_memory_manager": "Future per-agent memory layer.",
            "code_assembly": "Future module for combining completed subtask outputs safely.",
            "validation_runner": "Future module for running tests/validation after controlled execution.",
        }

    def _finish(
        self,
        *,
        run_id: str,
        workflow: Any | None,
        task_id: str | None,
        task: str,
        project_path: str,
        model_route: dict[str, Any] | None,
        planner_report_path: str | None,
        reports: list[str],
        status: str,
        reason: str,
        steps: list[ExecutionStep],
        subtask_plan_id: str | None = None,
        task_graph_id: str | None = None,
        root_task_id: str | None = None,
        ready_node_ids: list[str] | None = None,
        future_subtask_ids: list[str] | None = None,
        future_task_graph: dict[str, Any] | None = None,
    ) -> ExecutionResult:
        """
        Build final result, save report, update workflow, and log.

        This runs for success, failure, and blocked states.
        """
        workflow_id = getattr(workflow, "workflow_id", None)

        result = ExecutionResult(
            run_id=run_id,
            workflow_id=workflow_id,
            task_id=task_id,
            task=task,
            project_path=project_path,
            status=status,
            reason=reason,
            report_path=None,
            model_route=model_route,
            planner_report_path=planner_report_path,
            steps=steps,
            subtask_plan_id=subtask_plan_id,
            task_graph_id=task_graph_id,
            root_task_id=root_task_id,
            ready_node_ids=list(ready_node_ids or []),
            reports=list(reports),
            files_touched=[],
            future_subtask_ids=list(future_subtask_ids or []),
            future_pointer_records=[],
            future_context_chunks=[],
            future_task_graph=dict(future_task_graph or {}),
            validation_status="not_run",
            continuation={
                "can_continue": status in {"planned", "failed", "blocked"},
                "resume_from": "execution_report",
                "notes": (
                    "Future continuation can load this execution report, "
                    "workflow record, memory task, planner report, and Git history."
                ),
            },
            extension_points=self._extension_points(),
        )

        result.report_path = self._save_report(result)

        if workflow is not None:
            self.workflow_registry.add_report(workflow, result.report_path)
            self.workflow_registry.add_event(
                workflow=workflow,
                event_type="execution_loop_completed",
                agent="execution_loop",
                status=status,
                summary=reason,
                data={
                    "execution_report": result.report_path,
                    "planner_report": planner_report_path,
                },
            )
            self.workflow_registry.complete_workflow(workflow, status=status)

        self._log(result)
        return result

    def run(
        self,
        project_path: str,
        task: str,
        model_selection_mode: str | None = None,
    ) -> ExecutionResult:
        """
        Run the planning-only loop.

        model_selection_mode:
        - "auto" means ModelRouter selects from config.
        - "manual" means user chooses profile/model.
        - None means ModelRouter asks the user.
        """
        run_id = new_run_id()
        steps: list[ExecutionStep] = []

        workflow: Any | None = None
        task_id: str | None = None
        model_route_data: dict[str, Any] | None = None
        planner_report_path: str | None = None
        subtask_plan_id: str | None = None
        task_graph_id: str | None = None
        root_task_id: str | None = None
        ready_node_ids: list[str] = []
        future_subtask_ids: list[str] = []
        future_task_graph: dict[str, Any] = {}
        subtask_creation_failed = False
        report_paths: list[str] = []

        try:
            project_path = str(Path(project_path).expanduser().resolve())

            self._step(
                steps,
                name="intake",
                status="success",
                reason="Task received by safe execution loop.",
                data={
                    "run_id": run_id,
                    "task": task,
                    "project_path": project_path,
                    "model_selection_mode": model_selection_mode,
                },
            )

            workflow = self.workflow_registry.create_workflow(
                task=task,
                project_path=project_path,
            )

            self._step(
                steps,
                name="workflow_create",
                status="success",
                reason="Workflow record created.",
                data={"workflow_id": workflow.workflow_id},
            )

            route_kwargs: dict[str, Any] = {"agent_name": "task_planner_agent"}

            if model_selection_mode is not None:
                route_kwargs["selection_mode"] = model_selection_mode

            model_route = self.model_router.route_for_agent(**route_kwargs)
            model_route_data = asdict(model_route)

            self.workflow_registry.add_model_used(
                workflow=workflow,
                agent="task_planner_agent",
                profile=model_route.profile_name,
                model=model_route.model,
                provider=model_route.provider,
                backend_type=model_route.backend_type,
                selection_mode=model_route.selection_mode,
            )

            self._step(
                steps,
                name="model_route",
                status="success",
                reason="Model route selected and recorded.",
                data=model_route_data,
            )

            memory_task = self.memory.create_task(
                user_goal=task,
                project_id=None,
                risk_level="low",
            )

            task_id = memory_task.data.get("task_id") if memory_task.data else None

            self._step(
                steps,
                name="memory_task_create",
                status=memory_task.status,
                reason=memory_task.message,
                data=memory_task.data,
            )

            path_decision = self.policy.check_path(project_path)

            self._step(
                steps,
                name="scope_check",
                status=path_decision.status,
                reason=path_decision.reason,
                data={
                    "matched_rule": path_decision.matched_rule,
                },
            )

            if path_decision.status != "allowed":
                reason = "Project path is not allowed by scope policy."

                if task_id:
                    self.memory.add_action(
                        task_id=task_id,
                        tool_name="execution_loop",
                        command="scope_check",
                        result_summary=reason,
                        risk_level="low",
                        approved=False,
                    )
                    self.memory.add_decision(
                        task_id=task_id,
                        title="Project path blocked by scope policy",
                        decision=f"Stopped planning for path: {project_path}",
                        reason=path_decision.reason,
                    )
                    self.memory.complete_task(task_id)

                return self._finish(
                    run_id=run_id,
                    workflow=workflow,
                    task_id=task_id,
                    task=task,
                    project_path=project_path,
                    model_route=model_route_data,
                    planner_report_path=planner_report_path,
                    reports=report_paths,
                    status="blocked",
                    reason=reason,
                    steps=steps,
                )

            git_branch = self.git.current_branch(project_path)

            self._step(
                steps,
                name="git_branch",
                status=git_branch.status,
                reason=git_branch.reason,
                data={
                    "stdout": git_branch.stdout.strip(),
                    "stderr": git_branch.stderr.strip(),
                    "return_code": git_branch.return_code,
                },
            )

            git_status = self.git.status(project_path)

            self._step(
                steps,
                name="git_status",
                status=git_status.status,
                reason=git_status.reason,
                data={
                    "stdout": git_status.stdout.strip(),
                    "stderr": git_status.stderr.strip(),
                    "return_code": git_status.return_code,
                },
            )

            self.workflow_registry.add_event(
                workflow=workflow,
                event_type="planning_started",
                agent="task_planner_agent",
                status="started",
                summary="Task Planner started creating a task breakdown.",
                data={
                    "model_profile": model_route.profile_name,
                    "model": model_route.model,
                    "provider": model_route.provider,
                    "backend_type": model_route.backend_type,
                },
            )

            planner_result = self.task_planner.create_task_breakdown(
                project_path=project_path,
                task=task,
            )

            planner_report_path = planner_result.report_path

            self._step(
                steps,
                name="task_breakdown",
                status=planner_result.status,
                reason=planner_result.reason,
                data={
                    "report_path": planner_result.report_path,
                },
            )

            if planner_result.report_path:
                self.workflow_registry.add_report(workflow, planner_result.report_path)
                self._append_report(report_paths, planner_result.report_path)

            if planner_result.status == "success":
                try:
                    subtask_plan = self.subtask_manager.create_initial_plan(
                        workflow_id=workflow.workflow_id,
                        project_path=project_path,
                        task=task,
                        task_breakdown_report_path=planner_report_path,
                        agent_name="task_planner_agent",
                        strategy="agent_strategy",
                    )

                    task_graph = self.subtask_manager.create_graph_from_plan(
                        plan=subtask_plan,
                        project_path=project_path,
                    )

                    plan_summary = self.subtask_manager.summarize_plan(subtask_plan)
                    graph_summary = self.subtask_manager.task_graph.summarize_graph(task_graph)
                    ready_nodes = self.subtask_manager.task_graph.get_ready_nodes(task_graph)

                    subtask_plan_id = subtask_plan.plan_id
                    task_graph_id = task_graph.graph_id
                    root_task_id = task_graph.root_task_id
                    ready_node_ids = [node.node_id for node in ready_nodes]
                    future_subtask_ids = [
                        node.node_id
                        for node in task_graph.nodes.values()
                        if node.task_type != "root_task"
                    ]
                    future_task_graph = graph_summary

                    self._step(
                        steps,
                        name="subtask_plan_create",
                        status="success",
                        reason="Subtask plan and task graph created.",
                        data={
                            "plan_id": subtask_plan_id,
                            "graph_id": task_graph_id,
                            "root_task_id": root_task_id,
                            "subtask_count": len(subtask_plan.subtasks),
                            "ready_node_ids": ready_node_ids,
                            "subtask_node_ids": future_subtask_ids,
                            "plan_summary": plan_summary,
                            "graph_summary": graph_summary,
                        },
                    )

                    self.workflow_registry.add_event(
                        workflow=workflow,
                        event_type="subtask_plan_created",
                        agent="subtask_manager",
                        status="success",
                        summary="Subtask plan and task graph created in planning-only mode.",
                        data={
                            "plan_id": subtask_plan_id,
                            "graph_id": task_graph_id,
                            "root_task_id": root_task_id,
                            "subtask_count": len(subtask_plan.subtasks),
                            "ready_node_ids": ready_node_ids,
                        },
                    )

                except Exception as exc:
                    subtask_creation_failed = True

                    self._step(
                        steps,
                        name="subtask_plan_create",
                        status="failed",
                        reason=str(exc),
                        data={"error": str(exc)},
                    )

                    self.workflow_registry.add_event(
                        workflow=workflow,
                        event_type="subtask_plan_create_failed",
                        agent="subtask_manager",
                        status="failed",
                        summary="Subtask plan creation failed.",
                        data={"error": str(exc)},
                    )

            if planner_result.status != "success":
                final_status = "failed"
                reason = "Task breakdown failed."
            elif subtask_creation_failed:
                final_status = "failed"
                reason = "Subtask plan creation failed."
            else:
                final_status = "planned"
                reason = (
                    "Safe execution loop completed planning only. "
                    "No file edits were performed."
                )

            if task_id:
                self.memory.add_action(
                    task_id=task_id,
                    tool_name="execution_loop",
                    command="planning_only_run",
                    result_summary=reason,
                    risk_level="low",
                    approved=True,
                )

                self.memory.add_decision(
                    task_id=task_id,
                    title="Safe planning-only execution loop completed",
                    decision=(
                        "The execution loop created a workflow, selected a model "
                        "route, checked scope/Git, and generated a task breakdown."
                    ),
                    reason=(
                        "This validates orchestration before enabling controlled "
                        "file editing and execution."
                    ),
                )

                self.memory.complete_task(task_id)

            return self._finish(
                run_id=run_id,
                workflow=workflow,
                task_id=task_id,
                task=task,
                project_path=project_path,
                model_route=model_route_data,
                planner_report_path=planner_report_path,
                reports=report_paths,
                status=final_status,
                reason=reason,
                steps=steps,
                subtask_plan_id=subtask_plan_id,
                task_graph_id=task_graph_id,
                root_task_id=root_task_id,
                ready_node_ids=ready_node_ids,
                future_subtask_ids=future_subtask_ids,
                future_task_graph=future_task_graph,
            )

        except Exception as exc:
            self._step(
                steps,
                name="execution_error",
                status="failed",
                reason=str(exc),
                data={"traceback": traceback.format_exc()},
            )

            return self._finish(
                run_id=run_id,
                workflow=workflow,
                task_id=task_id,
                task=task,
                project_path=project_path,
                model_route=model_route_data,
                planner_report_path=planner_report_path,
                reports=report_paths,
                status="failed",
                reason="Safe execution loop failed before planning completed.",
                steps=steps,
            )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="safe-execution-loop",
        description="Planning-only safe execution loop for the private AI agent.",
    )

    parser.add_argument("--project", required=True, help="Project path")
    parser.add_argument("--task", required=True, help="Task to plan")
    parser.add_argument(
        "--model-mode",
        choices=["auto", "manual"],
        default=None,
        help="Model selection mode. If omitted, the model router asks the user.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print the final result as JSON instead of a human summary.",
    )

    return parser


def print_human_result(result: ExecutionResult) -> None:
    print()
    print("=== SAFE EXECUTION LOOP RESULT ===")
    print(f"Run ID: {result.run_id}")
    print(f"Workflow ID: {result.workflow_id}")
    print(f"Task ID: {result.task_id}")
    print(f"Status: {result.status}")
    print(f"Reason: {result.reason}")
    print(f"Report: {result.report_path}")
    print(f"Planner Report: {result.planner_report_path}")
    print(f"Subtask Plan ID: {result.subtask_plan_id}")
    print(f"Task Graph ID: {result.task_graph_id}")
    print(f"Root Task ID: {result.root_task_id}")
    print(f"Ready Nodes: {result.ready_node_ids}")
    print()
    print("Steps:")

    for step in result.steps:
        print(f"- {step.name}: {step.status} — {step.reason}")

    print()
    print("Future Extension Placeholders:")
    print(f"- Subtasks: {len(result.future_subtask_ids)}")
    print(f"- Task graph status: {result.future_task_graph.get('status') if result.future_task_graph else None}")
    print(f"- Pointer records: {len(result.future_pointer_records)}")
    print(f"- Context chunks: {len(result.future_context_chunks)}")
    print(f"- Files touched: {len(result.files_touched)}")
    print(f"- Validation status: {result.validation_status}")


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    loop = SafeExecutionLoop()

    result = loop.run(
        project_path=args.project,
        task=args.task,
        model_selection_mode=args.model_mode,
    )

    if args.json:
        print(json.dumps(json_safe(result), indent=2, ensure_ascii=False))
    else:
        print_human_result(result)


if __name__ == "__main__":
    main()
