from __future__ import annotations

import json
import os
import uuid
from dataclasses import asdict, dataclass, is_dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(
    os.environ.get("PRIVATE_AI_AGENT_ROOT", Path(__file__).resolve().parents[1])
).resolve()
TASK_GRAPHS_DIR = PROJECT_ROOT / "workflows" / "task_graphs"
REGISTRY_PATH = TASK_GRAPHS_DIR / "registry.json"

VALID_TASK_TYPES = {
    "root_task",
    "subtask",
    "validation",
    "repair",
    "integration",
}
VALID_NODE_STATUSES = {
    "pending",
    "in_progress",
    "completed",
    "failed",
    "blocked",
    "skipped",
}
VALID_DEPENDENCY_TYPES = {
    "blocks",
    "requires",
    "informs",
}
TERMINAL_NODE_STATUSES = {
    "completed",
    "failed",
    "blocked",
    "skipped",
}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def new_graph_id() -> str:
    return f"graph_{uuid.uuid4().hex[:16]}"


def new_node_id() -> str:
    return f"node_{uuid.uuid4().hex[:16]}"


def new_dependency_id() -> str:
    return f"dep_{uuid.uuid4().hex[:16]}"


def json_safe(value: Any) -> Any:
    if is_dataclass(value):
        return json_safe(asdict(value))
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, dict):
        return {str(key): json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [json_safe(item) for item in value]
    return value


def atomic_write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = path.with_suffix(path.suffix + ".tmp")
    temp_path.write_text(
        json.dumps(json_safe(data), indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    temp_path.replace(path)


@dataclass
class TaskNode:
    node_id: str
    parent_id: str | None
    workflow_id: str
    task_type: str
    title: str
    description: str
    assigned_agent: str | None
    model_profile: str | None
    model_provider: str | None
    model_name: str | None
    status: str
    priority: int
    dependencies: list[str]
    input_context: dict[str, Any]
    expected_output: dict[str, Any]
    files_to_touch: list[str]
    pointer_ids: list[str]
    report_paths: list[str]
    validation_status: str
    created_at: str
    updated_at: str


@dataclass
class TaskDependency:
    dependency_id: str
    source_node_id: str
    target_node_id: str
    dependency_type: str
    created_at: str


@dataclass
class TaskGraphRecord:
    graph_id: str
    workflow_id: str
    root_task_id: str
    project_path: str
    status: str
    nodes: dict[str, TaskNode]
    dependencies: list[TaskDependency]
    created_at: str
    updated_at: str


class TaskGraph:
    """
    File-backed task graph registry.

    The graph stores task and subtask structure only. It does not execute tasks,
    call models, edit files, or approve work.
    """

    def __init__(self, storage_dir: Path | None = None) -> None:
        self.storage_dir = storage_dir or TASK_GRAPHS_DIR
        self.registry_path = self.storage_dir / "registry.json"

    def create_graph(
        self,
        workflow_id: str,
        root_task_id: str,
        project_path: str,
        title: str,
        description: str,
    ) -> TaskGraphRecord:
        now = utc_now()
        root_node = TaskNode(
            node_id=root_task_id,
            parent_id=None,
            workflow_id=workflow_id,
            task_type="root_task",
            title=title,
            description=description,
            assigned_agent=None,
            model_profile=None,
            model_provider=None,
            model_name=None,
            status="pending",
            priority=0,
            dependencies=[],
            input_context={},
            expected_output={},
            files_to_touch=[],
            pointer_ids=[],
            report_paths=[],
            validation_status="not_run",
            created_at=now,
            updated_at=now,
        )
        graph = TaskGraphRecord(
            graph_id=new_graph_id(),
            workflow_id=workflow_id,
            root_task_id=root_task_id,
            project_path=str(Path(project_path).expanduser()),
            status="pending",
            nodes={root_node.node_id: root_node},
            dependencies=[],
            created_at=now,
            updated_at=now,
        )
        self.save_graph(graph)
        return graph

    def add_node(
        self,
        graph: TaskGraphRecord,
        parent_id: str | None,
        task_type: str,
        title: str,
        description: str,
        assigned_agent: str | None = None,
        priority: int = 100,
        dependencies: list[str] | None = None,
        input_context: dict[str, Any] | None = None,
        expected_output: dict[str, Any] | None = None,
        files_to_touch: list[str] | None = None,
    ) -> TaskNode:
        self._validate_task_type(task_type)

        if parent_id is not None and parent_id not in graph.nodes:
            raise ValueError(f"Parent node does not exist: {parent_id}")

        now = utc_now()
        dependency_ids = list(dependencies or [])

        for dependency_id in dependency_ids:
            if dependency_id not in graph.nodes:
                raise ValueError(f"Dependency node does not exist: {dependency_id}")

        node = TaskNode(
            node_id=new_node_id(),
            parent_id=parent_id,
            workflow_id=graph.workflow_id,
            task_type=task_type,
            title=title,
            description=description,
            assigned_agent=assigned_agent,
            model_profile=None,
            model_provider=None,
            model_name=None,
            status="pending",
            priority=priority,
            dependencies=dependency_ids,
            input_context=dict(input_context or {}),
            expected_output=dict(expected_output or {}),
            files_to_touch=list(files_to_touch or []),
            pointer_ids=[],
            report_paths=[],
            validation_status="not_run",
            created_at=now,
            updated_at=now,
        )
        graph.nodes[node.node_id] = node

        for source_node_id in dependency_ids:
            self._append_dependency(
                graph=graph,
                source_node_id=source_node_id,
                target_node_id=node.node_id,
                dependency_type="requires",
                created_at=now,
            )

        cycle_errors = self.validate_graph(graph)
        if cycle_errors:
            graph.nodes.pop(node.node_id, None)
            graph.dependencies = [
                dependency
                for dependency in graph.dependencies
                if dependency.target_node_id != node.node_id
            ]
            raise ValueError("; ".join(cycle_errors))

        graph.updated_at = now
        self.save_graph(graph)
        return node

    def add_dependency(
        self,
        graph: TaskGraphRecord,
        source_node_id: str,
        target_node_id: str,
        dependency_type: str = "requires",
    ) -> TaskGraphRecord:
        self._validate_dependency_type(dependency_type)

        if source_node_id not in graph.nodes:
            raise ValueError(f"Source node does not exist: {source_node_id}")
        if target_node_id not in graph.nodes:
            raise ValueError(f"Target node does not exist: {target_node_id}")
        if source_node_id == target_node_id:
            raise ValueError("A node cannot depend on itself.")

        self._append_dependency(
            graph=graph,
            source_node_id=source_node_id,
            target_node_id=target_node_id,
            dependency_type=dependency_type,
            created_at=utc_now(),
        )

        errors = self.validate_graph(graph)
        if errors:
            graph.dependencies.pop()
            graph.nodes[target_node_id].dependencies = [
                dependency_id
                for dependency_id in graph.nodes[target_node_id].dependencies
                if dependency_id != source_node_id
            ]
            raise ValueError("; ".join(errors))

        graph.updated_at = utc_now()
        self.save_graph(graph)
        return graph

    def update_node_status(
        self,
        graph: TaskGraphRecord,
        node_id: str,
        status: str,
        validation_status: str | None = None,
    ) -> TaskGraphRecord:
        self._validate_status(status)

        if node_id not in graph.nodes:
            raise ValueError(f"Node does not exist: {node_id}")

        node = graph.nodes[node_id]
        now = utc_now()
        node.status = status
        node.updated_at = now

        if validation_status is not None:
            node.validation_status = validation_status

        graph.updated_at = now
        self._refresh_graph_status(graph)
        self.save_graph(graph)
        return graph

    def assign_model_route(
        self,
        graph: TaskGraphRecord,
        node_id: str,
        model_profile: str | None = None,
        model_provider: str | None = None,
        model_name: str | None = None,
    ) -> TaskGraphRecord:
        if node_id not in graph.nodes:
            raise ValueError(f"Node does not exist: {node_id}")

        node = graph.nodes[node_id]
        now = utc_now()
        node.model_profile = model_profile
        node.model_provider = model_provider
        node.model_name = model_name
        node.updated_at = now
        graph.updated_at = now
        self.save_graph(graph)
        return graph

    def add_report(
        self,
        graph: TaskGraphRecord,
        node_id: str,
        report_path: str,
    ) -> TaskGraphRecord:
        if node_id not in graph.nodes:
            raise ValueError(f"Node does not exist: {node_id}")

        node = graph.nodes[node_id]

        if report_path not in node.report_paths:
            node.report_paths.append(report_path)

        node.updated_at = utc_now()
        graph.updated_at = node.updated_at
        self.save_graph(graph)
        return graph

    def add_pointer(
        self,
        graph: TaskGraphRecord,
        node_id: str,
        pointer_id: str,
    ) -> TaskGraphRecord:
        if node_id not in graph.nodes:
            raise ValueError(f"Node does not exist: {node_id}")

        node = graph.nodes[node_id]

        if pointer_id not in node.pointer_ids:
            node.pointer_ids.append(pointer_id)

        node.updated_at = utc_now()
        graph.updated_at = node.updated_at
        self.save_graph(graph)
        return graph

    def get_ready_nodes(self, graph: TaskGraphRecord) -> list[TaskNode]:
        ready_nodes: list[TaskNode] = []

        for node in graph.nodes.values():
            if node.status != "pending":
                continue

            dependencies_complete = all(
                graph.nodes.get(dependency_id) is not None
                and graph.nodes[dependency_id].status == "completed"
                for dependency_id in node.dependencies
            )

            if dependencies_complete:
                ready_nodes.append(node)

        return sorted(ready_nodes, key=lambda item: (item.priority, item.created_at))

    def get_blocked_nodes(self, graph: TaskGraphRecord) -> list[TaskNode]:
        blocked_nodes: list[TaskNode] = []

        for node in graph.nodes.values():
            if node.status != "pending":
                continue

            dependency_statuses = [
                graph.nodes[dependency_id].status
                for dependency_id in node.dependencies
                if dependency_id in graph.nodes
            ]

            if any(status in {"failed", "blocked"} for status in dependency_statuses):
                blocked_nodes.append(node)

        return sorted(blocked_nodes, key=lambda item: (item.priority, item.created_at))

    def topological_nodes(self, graph: TaskGraphRecord) -> list[TaskNode]:
        remaining = set(graph.nodes)
        ordered: list[TaskNode] = []

        while remaining:
            ready = sorted(
                node_id
                for node_id in remaining
                if all(
                    dependency_id not in remaining
                    for dependency_id in graph.nodes[node_id].dependencies
                )
            )

            if not ready:
                raise ValueError("Task graph contains a dependency cycle.")

            for node_id in ready:
                remaining.remove(node_id)
                ordered.append(graph.nodes[node_id])

        return ordered

    def validate_graph(self, graph: TaskGraphRecord) -> list[str]:
        errors: list[str] = []

        if graph.root_task_id not in graph.nodes:
            errors.append(f"Root task node is missing: {graph.root_task_id}")

        for node_id, node in graph.nodes.items():
            if node.node_id != node_id:
                errors.append(f"Node key does not match node_id: {node_id}")
            if node.task_type not in VALID_TASK_TYPES:
                errors.append(f"Invalid task_type for {node_id}: {node.task_type}")
            if node.status not in VALID_NODE_STATUSES:
                errors.append(f"Invalid status for {node_id}: {node.status}")
            if node.parent_id is not None and node.parent_id not in graph.nodes:
                errors.append(f"Missing parent for {node_id}: {node.parent_id}")

            for dependency_id in node.dependencies:
                if dependency_id not in graph.nodes:
                    errors.append(
                        f"Missing dependency for {node_id}: {dependency_id}"
                    )

        dependency_pairs = set()
        for dependency in graph.dependencies:
            pair = (dependency.source_node_id, dependency.target_node_id)

            if dependency.dependency_type not in VALID_DEPENDENCY_TYPES:
                errors.append(
                    "Invalid dependency_type for "
                    f"{dependency.dependency_id}: {dependency.dependency_type}"
                )
            if dependency.source_node_id not in graph.nodes:
                errors.append(
                    f"Missing dependency source: {dependency.source_node_id}"
                )
            if dependency.target_node_id not in graph.nodes:
                errors.append(
                    f"Missing dependency target: {dependency.target_node_id}"
                )
            if pair in dependency_pairs:
                errors.append(
                    "Duplicate dependency from "
                    f"{dependency.source_node_id} to {dependency.target_node_id}"
                )

            dependency_pairs.add(pair)

        if not errors:
            try:
                self.topological_nodes(graph)
            except ValueError as exc:
                errors.append(str(exc))

        return errors

    def summarize_graph(self, graph: TaskGraphRecord) -> dict[str, Any]:
        status_counts: dict[str, int] = {}
        task_type_counts: dict[str, int] = {}

        for node in graph.nodes.values():
            status_counts[node.status] = status_counts.get(node.status, 0) + 1
            task_type_counts[node.task_type] = (
                task_type_counts.get(node.task_type, 0) + 1
            )

        return {
            "graph_id": graph.graph_id,
            "workflow_id": graph.workflow_id,
            "root_task_id": graph.root_task_id,
            "status": graph.status,
            "node_count": len(graph.nodes),
            "dependency_count": len(graph.dependencies),
            "ready_count": len(self.get_ready_nodes(graph)),
            "blocked_count": len(self.get_blocked_nodes(graph)),
            "status_counts": status_counts,
            "task_type_counts": task_type_counts,
            "validation_errors": self.validate_graph(graph),
            "updated_at": graph.updated_at,
        }

    def save_graph(self, graph: TaskGraphRecord) -> str:
        errors = self.validate_graph(graph)
        if errors:
            raise ValueError("; ".join(errors))

        self.storage_dir.mkdir(parents=True, exist_ok=True)
        graph_path = self._graph_path(graph.graph_id)
        atomic_write_json(graph_path, graph)
        self._update_registry(graph, graph_path)
        return str(graph_path)

    def load_graph(self, graph_id: str) -> TaskGraphRecord:
        graph_path = self._graph_path(graph_id)
        data = json.loads(graph_path.read_text(encoding="utf-8"))
        return self._record_from_dict(data)

    def list_graphs(self) -> list[dict[str, Any]]:
        if not self.registry_path.exists():
            return []

        data = json.loads(self.registry_path.read_text(encoding="utf-8"))
        return list(data.get("graphs", []))

    def _graph_path(self, graph_id: str) -> Path:
        return self.storage_dir / f"{graph_id}.json"

    def _update_registry(self, graph: TaskGraphRecord, graph_path: Path) -> None:
        registry = {"graphs": []}

        if self.registry_path.exists():
            registry = json.loads(self.registry_path.read_text(encoding="utf-8"))

        entries = [
            item
            for item in registry.get("graphs", [])
            if item.get("graph_id") != graph.graph_id
        ]
        entries.append(
            {
                "graph_id": graph.graph_id,
                "workflow_id": graph.workflow_id,
                "root_task_id": graph.root_task_id,
                "project_path": graph.project_path,
                "status": graph.status,
                "node_count": len(graph.nodes),
                "path": str(graph_path),
                "created_at": graph.created_at,
                "updated_at": graph.updated_at,
            }
        )
        registry["graphs"] = sorted(entries, key=lambda item: item["created_at"])
        atomic_write_json(self.registry_path, registry)

    def _refresh_graph_status(self, graph: TaskGraphRecord) -> None:
        statuses = {node.status for node in graph.nodes.values()}

        if "blocked" in statuses:
            graph.status = "blocked"
        elif "failed" in statuses:
            graph.status = "failed"
        elif statuses and statuses <= {"completed", "skipped"}:
            graph.status = "completed"
        elif "in_progress" in statuses:
            graph.status = "in_progress"
        else:
            graph.status = "pending"

    def _append_dependency(
        self,
        graph: TaskGraphRecord,
        source_node_id: str,
        target_node_id: str,
        dependency_type: str,
        created_at: str,
    ) -> None:
        self._validate_dependency_type(dependency_type)

        target = graph.nodes[target_node_id]
        if source_node_id not in target.dependencies:
            target.dependencies.append(source_node_id)

        already_exists = any(
            dependency.source_node_id == source_node_id
            and dependency.target_node_id == target_node_id
            for dependency in graph.dependencies
        )

        if not already_exists:
            graph.dependencies.append(
                TaskDependency(
                    dependency_id=new_dependency_id(),
                    source_node_id=source_node_id,
                    target_node_id=target_node_id,
                    dependency_type=dependency_type,
                    created_at=created_at,
                )
            )

    def _validate_task_type(self, task_type: str) -> None:
        if task_type not in VALID_TASK_TYPES:
            raise ValueError(
                f"Invalid task_type: {task_type}. "
                f"Expected one of: {sorted(VALID_TASK_TYPES)}"
            )

    def _validate_status(self, status: str) -> None:
        if status not in VALID_NODE_STATUSES:
            raise ValueError(
                f"Invalid status: {status}. "
                f"Expected one of: {sorted(VALID_NODE_STATUSES)}"
            )

    def _validate_dependency_type(self, dependency_type: str) -> None:
        if dependency_type not in VALID_DEPENDENCY_TYPES:
            raise ValueError(
                f"Invalid dependency_type: {dependency_type}. "
                f"Expected one of: {sorted(VALID_DEPENDENCY_TYPES)}"
            )

    def _record_from_dict(self, data: dict[str, Any]) -> TaskGraphRecord:
        nodes = {
            node_id: TaskNode(**node_data)
            for node_id, node_data in data.get("nodes", {}).items()
        }
        dependencies = [
            TaskDependency(**dependency_data)
            for dependency_data in data.get("dependencies", [])
        ]

        return TaskGraphRecord(
            graph_id=data["graph_id"],
            workflow_id=data["workflow_id"],
            root_task_id=data["root_task_id"],
            project_path=data["project_path"],
            status=data["status"],
            nodes=nodes,
            dependencies=dependencies,
            created_at=data["created_at"],
            updated_at=data["updated_at"],
        )


def _demo() -> None:
    graph_store = TaskGraph()
    graph = graph_store.create_graph(
        workflow_id="workflow_demo",
        root_task_id="task_demo",
        project_path="/workspace/private-ai-agent",
        title="Demo root task",
        description="Create a sample planning-only task graph.",
    )
    first_node = graph_store.add_node(
        graph=graph,
        parent_id=graph.root_task_id,
        task_type="subtask",
        title="Analyze requirements",
        description="Read the task request and identify constraints.",
        assigned_agent="task_planner_agent",
        priority=10,
    )
    graph_store.add_node(
        graph=graph,
        parent_id=graph.root_task_id,
        task_type="validation",
        title="Validate graph structure",
        description="Confirm the graph can be loaded and continued later.",
        assigned_agent="report_agent",
        priority=20,
        dependencies=[first_node.node_id],
    )

    path = graph_store.save_graph(graph)
    ready = graph_store.get_ready_nodes(graph)
    summary = graph_store.summarize_graph(graph)

    print("=== TASK GRAPH DEMO ===")
    print(f"Graph ID: {graph.graph_id}")
    print(f"Path: {path}")
    print(f"Ready nodes: {len(ready)}")
    print(f"Validation errors: {len(summary['validation_errors'])}")


if __name__ == "__main__":
    _demo()
