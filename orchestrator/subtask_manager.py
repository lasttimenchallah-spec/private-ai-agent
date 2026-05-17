from __future__ import annotations

import json
import uuid
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from orchestrator.task_graph import (
    TASK_GRAPHS_DIR,
    TaskGraph,
    TaskGraphRecord,
    atomic_write_json,
    utc_now,
)


def new_plan_id() -> str:
    return f"plan_{uuid.uuid4().hex[:16]}"


def new_root_task_id() -> str:
    return f"task_{uuid.uuid4().hex[:16]}"


@dataclass
class SubtaskPlan:
    plan_id: str
    workflow_id: str
    graph_id: str
    root_task_id: str
    strategy: str
    subtasks: list[dict[str, Any]]
    created_at: str


class SubtaskManager:
    """
    Creates deterministic task/subtask structure.

    This manager does not execute subtasks, call models, edit files, or approve
    work. It only prepares structure that future executors can consume.
    """

    def __init__(
        self,
        task_graph: TaskGraph | None = None,
        storage_dir: Path | None = None,
    ) -> None:
        self.task_graph = task_graph or TaskGraph(storage_dir=storage_dir)
        self.storage_dir = storage_dir or TASK_GRAPHS_DIR

    def create_initial_plan(
        self,
        workflow_id: str,
        project_path: str,
        task: str,
        task_breakdown_report_path: str | None = None,
        strategy: str = "manual_structured",
    ) -> SubtaskPlan:
        root_task_id = new_root_task_id()
        subtasks = self.suggest_subtasks_from_text(task)

        shared_context = {
            "project_path": project_path,
            "source_task": task,
            "task_breakdown_report_path": task_breakdown_report_path,
        }

        for subtask in subtasks:
            subtask.setdefault("input_context", {})
            subtask["input_context"].update(shared_context)
            subtask.setdefault("model_selection_mode", None)
            subtask.setdefault("model_profile", None)
            subtask.setdefault("model_provider", None)
            subtask.setdefault("model_name", None)
            subtask.setdefault("context_strategy", "standard")
            subtask.setdefault("output_strategy", "single_report")
            subtask.setdefault("pointer_strategy", "none_yet")

        plan = SubtaskPlan(
            plan_id=new_plan_id(),
            workflow_id=workflow_id,
            graph_id="",
            root_task_id=root_task_id,
            strategy=strategy,
            subtasks=subtasks,
            created_at=utc_now(),
        )
        self.save_plan(plan)
        return plan

    def create_graph_from_plan(
        self,
        plan: SubtaskPlan,
        project_path: str,
    ) -> TaskGraphRecord:
        errors = self.validate_plan(plan)
        if errors:
            raise ValueError("; ".join(errors))

        graph = self.task_graph.create_graph(
            workflow_id=plan.workflow_id,
            root_task_id=plan.root_task_id,
            project_path=project_path,
            title="Root workflow task",
            description=(
                "Root task created from a SubtaskPlan. Future versions can "
                "replace this title and description with planner output."
            ),
        )
        plan.graph_id = graph.graph_id
        key_to_node_id: dict[str, str] = {}

        for subtask in plan.subtasks:
            node = self.task_graph.add_node(
                graph=graph,
                parent_id=graph.root_task_id,
                task_type=subtask.get("task_type", "subtask"),
                title=subtask["title"],
                description=subtask["description"],
                assigned_agent=subtask.get("assigned_agent"),
                priority=int(subtask.get("priority", 100)),
                dependencies=[],
                input_context=subtask.get("input_context", {}),
                expected_output=subtask.get("expected_output", {}),
                files_to_touch=subtask.get("files_to_touch", []),
            )
            key_to_node_id[subtask["plan_key"]] = node.node_id

            if any(
                subtask.get(key) is not None
                for key in ("model_profile", "model_provider", "model_name")
            ):
                self.task_graph.assign_model_route(
                    graph=graph,
                    node_id=node.node_id,
                    model_profile=subtask.get("model_profile"),
                    model_provider=subtask.get("model_provider"),
                    model_name=subtask.get("model_name"),
                )

        for subtask in plan.subtasks:
            target_node_id = key_to_node_id[subtask["plan_key"]]

            for dependency_key in subtask.get("depends_on", []):
                self.task_graph.add_dependency(
                    graph=graph,
                    source_node_id=key_to_node_id[dependency_key],
                    target_node_id=target_node_id,
                    dependency_type="requires",
                )

        self.save_plan(plan)
        self.task_graph.save_graph(graph)
        return graph

    def suggest_subtasks_from_text(self, task: str) -> list[dict[str, Any]]:
        return [
            {
                "plan_key": "analyze_requirements",
                "task_type": "subtask",
                "title": "Analyze requirements",
                "description": (
                    "Read the task request, identify constraints, and list "
                    "the expected deliverables."
                ),
                "assigned_agent": "task_planner_agent",
                "priority": 10,
                "depends_on": [],
                "expected_output": {
                    "type": "analysis",
                    "description": "Clear requirement summary and constraints.",
                },
                "files_to_touch": [],
            },
            {
                "plan_key": "map_files_and_architecture",
                "task_type": "subtask",
                "title": "Map files and architecture",
                "description": (
                    "Identify the modules, configs, reports, and specs that "
                    "the task may need to touch."
                ),
                "assigned_agent": "developer_agent",
                "priority": 20,
                "depends_on": ["analyze_requirements"],
                "expected_output": {
                    "type": "architecture_map",
                    "description": "Relevant files and integration points.",
                },
                "files_to_touch": [],
            },
            {
                "plan_key": "implement_core_change",
                "task_type": "subtask",
                "title": "Implement core change",
                "description": (
                    "Prepare the main code change after the architecture is "
                    "understood and policy constraints are known."
                ),
                "assigned_agent": "developer_agent",
                "priority": 30,
                "depends_on": ["map_files_and_architecture"],
                "expected_output": {
                    "type": "implementation_plan",
                    "description": "Specific implementation steps or code patch.",
                },
                "files_to_touch": [],
            },
            {
                "plan_key": "integrate_change",
                "task_type": "integration",
                "title": "Integrate change",
                "description": (
                    "Connect the core change to surrounding workflow, memory, "
                    "policy, report, or registry systems."
                ),
                "assigned_agent": "developer_agent",
                "priority": 40,
                "depends_on": ["implement_core_change"],
                "expected_output": {
                    "type": "integration_notes",
                    "description": "Integration checklist and affected boundaries.",
                },
                "files_to_touch": [],
            },
            {
                "plan_key": "validate_result",
                "task_type": "validation",
                "title": "Validate result",
                "description": (
                    "Define compile, unit, smoke, or manual validation steps "
                    "needed before the workflow can be trusted."
                ),
                "assigned_agent": "report_agent",
                "priority": 50,
                "depends_on": ["integrate_change"],
                "expected_output": {
                    "type": "validation_plan",
                    "description": "Validation commands and expected output.",
                },
                "files_to_touch": [],
            },
            {
                "plan_key": "create_report",
                "task_type": "subtask",
                "title": "Create report",
                "description": (
                    "Summarize what changed, what was validated, and what "
                    "should happen next."
                ),
                "assigned_agent": "report_agent",
                "priority": 60,
                "depends_on": ["validate_result"],
                "expected_output": {
                    "type": "report",
                    "description": "Traceable task or subtask report.",
                },
                "files_to_touch": [],
            },
        ]

    def validate_plan(self, plan: SubtaskPlan) -> list[str]:
        errors: list[str] = []
        seen_keys: set[str] = set()

        for index, subtask in enumerate(plan.subtasks):
            plan_key = subtask.get("plan_key")

            if not plan_key:
                errors.append(f"Subtask {index} is missing plan_key.")
                continue

            if plan_key in seen_keys:
                errors.append(f"Duplicate subtask plan_key: {plan_key}")

            seen_keys.add(plan_key)

            if not subtask.get("title"):
                errors.append(f"Subtask {plan_key} is missing title.")
            if not subtask.get("description"):
                errors.append(f"Subtask {plan_key} is missing description.")
            if plan_key in subtask.get("depends_on", []):
                errors.append(f"Subtask {plan_key} cannot depend on itself.")

        for subtask in plan.subtasks:
            plan_key = subtask.get("plan_key")

            for dependency_key in subtask.get("depends_on", []):
                if dependency_key not in seen_keys:
                    errors.append(
                        f"Subtask {plan_key} depends on missing key: {dependency_key}"
                    )

        if not errors:
            errors.extend(self._detect_plan_cycles(plan))

        return errors

    def summarize_plan(self, plan: SubtaskPlan) -> dict[str, Any]:
        agent_counts: dict[str, int] = {}
        task_type_counts: dict[str, int] = {}

        for subtask in plan.subtasks:
            agent = subtask.get("assigned_agent") or "unassigned"
            task_type = subtask.get("task_type", "subtask")
            agent_counts[agent] = agent_counts.get(agent, 0) + 1
            task_type_counts[task_type] = task_type_counts.get(task_type, 0) + 1

        return {
            "plan_id": plan.plan_id,
            "workflow_id": plan.workflow_id,
            "graph_id": plan.graph_id,
            "root_task_id": plan.root_task_id,
            "strategy": plan.strategy,
            "subtask_count": len(plan.subtasks),
            "agent_counts": agent_counts,
            "task_type_counts": task_type_counts,
            "validation_errors": self.validate_plan(plan),
            "created_at": plan.created_at,
        }

    def save_plan(self, plan: SubtaskPlan) -> str:
        errors = self.validate_plan(plan)
        if errors:
            raise ValueError("; ".join(errors))

        path = self._plan_path(plan.plan_id)
        atomic_write_json(path, asdict(plan))
        return str(path)

    def load_plan(self, plan_id: str) -> SubtaskPlan:
        data = json.loads(self._plan_path(plan_id).read_text(encoding="utf-8"))
        return SubtaskPlan(**data)

    def _plan_path(self, plan_id: str) -> Path:
        return self.storage_dir / f"{plan_id}.json"

    def _detect_plan_cycles(self, plan: SubtaskPlan) -> list[str]:
        graph = {
            subtask["plan_key"]: list(subtask.get("depends_on", []))
            for subtask in plan.subtasks
        }
        visiting: set[str] = set()
        visited: set[str] = set()

        def visit(plan_key: str) -> bool:
            if plan_key in visiting:
                return True
            if plan_key in visited:
                return False

            visiting.add(plan_key)

            for dependency_key in graph.get(plan_key, []):
                if visit(dependency_key):
                    return True

            visiting.remove(plan_key)
            visited.add(plan_key)
            return False

        for plan_key in graph:
            if visit(plan_key):
                return [f"Subtask plan contains a dependency cycle at: {plan_key}"]

        return []


def _demo() -> None:
    manager = SubtaskManager()
    plan = manager.create_initial_plan(
        workflow_id="workflow_demo",
        project_path="/workspace/private-ai-agent",
        task="Plan the next efficient implementation step for the private AI agent platform.",
    )
    graph = manager.create_graph_from_plan(
        plan=plan,
        project_path="/workspace/private-ai-agent",
    )
    summary = manager.summarize_plan(plan)

    print("=== SUBTASK MANAGER DEMO ===")
    print(f"Plan ID: {plan.plan_id}")
    print(f"Plan path: {manager.save_plan(plan)}")
    print(f"Graph ID: {graph.graph_id}")
    print(f"Graph path: {manager.task_graph.save_graph(graph)}")
    print(f"Subtasks: {len(plan.subtasks)}")
    print(f"Validation errors: {len(summary['validation_errors'])}")


if __name__ == "__main__":
    _demo()
