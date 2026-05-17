from __future__ import annotations

import ast
import json
import os
import uuid
from dataclasses import asdict, dataclass, field, is_dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(
    os.environ.get("PRIVATE_AI_AGENT_ROOT", Path(__file__).resolve().parents[1])
).resolve()

POINTERS_DIR = PROJECT_ROOT / "workflows" / "pointers"
POINTER_REGISTRY_PATH = POINTERS_DIR / "registry.json"

VALID_TARGET_TYPES = {
    "file",
    "function",
    "class",
    "method",
    "region",
    "config",
    "test",
    "documentation",
    "unknown",
}

VALID_POINTER_STATUSES = {
    "planned",
    "active",
    "completed",
    "failed",
    "blocked",
    "stale",
}

VALID_VALIDATION_STATUSES = {
    "not_run",
    "pending",
    "passed",
    "failed",
    "skipped",
}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def new_pointer_id() -> str:
    return f"ptr_{uuid.uuid4().hex[:16]}"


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
class PointerRecord:
    """
    A pointer identifies one exact edit target.

    It does not edit the file.
    It only records where future work should happen.
    """

    pointer_id: str
    workflow_id: str
    task_id: str | None
    subtask_id: str | None
    graph_id: str | None
    node_id: str | None

    project_path: str
    file_path: str

    target_type: str
    target_name: str | None
    anchor_id: str | None

    line_start: int | None
    line_end: int | None

    purpose: str
    edit_policy: str
    owner_agent: str | None

    status: str
    validation_status: str

    report_paths: list[str] = field(default_factory=list)
    related_pointer_ids: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    created_at: str = field(default_factory=utc_now)
    updated_at: str = field(default_factory=utc_now)


@dataclass
class PointerRegistryRecord:
    """
    A registry groups pointers for a workflow.

    One workflow can have many pointers.
    """

    registry_id: str
    workflow_id: str
    project_path: str
    status: str
    pointers: dict[str, PointerRecord]
    created_at: str
    updated_at: str


class PointerRegistry:
    """
    File-backed pointer registry.

    Responsibilities:
    - create edit pointers
    - save/load pointer registries
    - list pointers for a workflow, task, subtask, node, file, or symbol
    - update pointer status
    - attach reports to pointers
    - optionally scan Python files for functions/classes as pointer candidates

    Non-responsibilities:
    - it does not edit files
    - it does not call models
    - it does not execute commands
    - it does not approve work
    """

    def __init__(self, storage_dir: Path | None = None) -> None:
        self.storage_dir = storage_dir or POINTERS_DIR
        self.index_path = self.storage_dir / "registry.json"

    def create_registry(
        self,
        workflow_id: str,
        project_path: str,
    ) -> PointerRegistryRecord:
        now = utc_now()

        record = PointerRegistryRecord(
            registry_id=f"pointer_registry_{uuid.uuid4().hex[:16]}",
            workflow_id=workflow_id,
            project_path=str(Path(project_path).expanduser()),
            status="active",
            pointers={},
            created_at=now,
            updated_at=now,
        )

        self.save_registry(record)
        return record

    def create_pointer(
        self,
        registry: PointerRegistryRecord,
        file_path: str,
        purpose: str,
        target_type: str = "unknown",
        target_name: str | None = None,
        anchor_id: str | None = None,
        line_start: int | None = None,
        line_end: int | None = None,
        task_id: str | None = None,
        subtask_id: str | None = None,
        graph_id: str | None = None,
        node_id: str | None = None,
        owner_agent: str | None = None,
        edit_policy: str = "targeted_edit_only",
        metadata: dict[str, Any] | None = None,
    ) -> PointerRecord:
        self._validate_target_type(target_type)
        self._validate_line_range(line_start, line_end)

        now = utc_now()

        pointer = PointerRecord(
            pointer_id=new_pointer_id(),
            workflow_id=registry.workflow_id,
            task_id=task_id,
            subtask_id=subtask_id,
            graph_id=graph_id,
            node_id=node_id,
            project_path=registry.project_path,
            file_path=str(Path(file_path)),
            target_type=target_type,
            target_name=target_name,
            anchor_id=anchor_id,
            line_start=line_start,
            line_end=line_end,
            purpose=purpose,
            edit_policy=edit_policy,
            owner_agent=owner_agent,
            status="planned",
            validation_status="not_run",
            metadata=dict(metadata or {}),
            created_at=now,
            updated_at=now,
        )

        registry.pointers[pointer.pointer_id] = pointer
        registry.updated_at = now
        self.save_registry(registry)
        return pointer

    def update_pointer_status(
        self,
        registry: PointerRegistryRecord,
        pointer_id: str,
        status: str,
        validation_status: str | None = None,
    ) -> PointerRegistryRecord:
        self._validate_pointer_status(status)

        if validation_status is not None:
            self._validate_validation_status(validation_status)

        pointer = self._get_pointer_or_raise(registry, pointer_id)
        pointer.status = status

        if validation_status is not None:
            pointer.validation_status = validation_status

        pointer.updated_at = utc_now()
        registry.updated_at = pointer.updated_at
        self.save_registry(registry)
        return registry

    def add_report(
        self,
        registry: PointerRegistryRecord,
        pointer_id: str,
        report_path: str,
    ) -> PointerRegistryRecord:
        pointer = self._get_pointer_or_raise(registry, pointer_id)

        if report_path not in pointer.report_paths:
            pointer.report_paths.append(report_path)

        pointer.updated_at = utc_now()
        registry.updated_at = pointer.updated_at
        self.save_registry(registry)
        return registry

    def relate_pointers(
        self,
        registry: PointerRegistryRecord,
        pointer_id: str,
        related_pointer_id: str,
    ) -> PointerRegistryRecord:
        pointer = self._get_pointer_or_raise(registry, pointer_id)
        self._get_pointer_or_raise(registry, related_pointer_id)

        if related_pointer_id not in pointer.related_pointer_ids:
            pointer.related_pointer_ids.append(related_pointer_id)

        pointer.updated_at = utc_now()
        registry.updated_at = pointer.updated_at
        self.save_registry(registry)
        return registry

    def list_pointers(
        self,
        registry: PointerRegistryRecord,
        *,
        task_id: str | None = None,
        subtask_id: str | None = None,
        graph_id: str | None = None,
        node_id: str | None = None,
        file_path: str | None = None,
        target_type: str | None = None,
        status: str | None = None,
    ) -> list[PointerRecord]:
        pointers = list(registry.pointers.values())

        if task_id is not None:
            pointers = [item for item in pointers if item.task_id == task_id]
        if subtask_id is not None:
            pointers = [item for item in pointers if item.subtask_id == subtask_id]
        if graph_id is not None:
            pointers = [item for item in pointers if item.graph_id == graph_id]
        if node_id is not None:
            pointers = [item for item in pointers if item.node_id == node_id]
        if file_path is not None:
            pointers = [item for item in pointers if item.file_path == file_path]
        if target_type is not None:
            pointers = [item for item in pointers if item.target_type == target_type]
        if status is not None:
            pointers = [item for item in pointers if item.status == status]

        return sorted(pointers, key=lambda item: (item.file_path, item.line_start or 0))

    def summarize_registry(self, registry: PointerRegistryRecord) -> dict[str, Any]:
        status_counts: dict[str, int] = {}
        target_type_counts: dict[str, int] = {}
        file_counts: dict[str, int] = {}

        for pointer in registry.pointers.values():
            status_counts[pointer.status] = status_counts.get(pointer.status, 0) + 1
            target_type_counts[pointer.target_type] = (
                target_type_counts.get(pointer.target_type, 0) + 1
            )
            file_counts[pointer.file_path] = file_counts.get(pointer.file_path, 0) + 1

        return {
            "registry_id": registry.registry_id,
            "workflow_id": registry.workflow_id,
            "project_path": registry.project_path,
            "status": registry.status,
            "pointer_count": len(registry.pointers),
            "status_counts": status_counts,
            "target_type_counts": target_type_counts,
            "file_counts": file_counts,
            "validation_errors": self.validate_registry(registry),
            "updated_at": registry.updated_at,
        }

    def validate_registry(self, registry: PointerRegistryRecord) -> list[str]:
        errors: list[str] = []

        for pointer_id, pointer in registry.pointers.items():
            if pointer.pointer_id != pointer_id:
                errors.append(f"Pointer key does not match pointer_id: {pointer_id}")

            if pointer.target_type not in VALID_TARGET_TYPES:
                errors.append(
                    f"Invalid target_type for {pointer_id}: {pointer.target_type}"
                )

            if pointer.status not in VALID_POINTER_STATUSES:
                errors.append(f"Invalid status for {pointer_id}: {pointer.status}")

            if pointer.validation_status not in VALID_VALIDATION_STATUSES:
                errors.append(
                    "Invalid validation_status for "
                    f"{pointer_id}: {pointer.validation_status}"
                )

            if pointer.line_start is not None and pointer.line_start < 1:
                errors.append(f"line_start must be >= 1 for {pointer_id}")

            if pointer.line_end is not None and pointer.line_end < 1:
                errors.append(f"line_end must be >= 1 for {pointer_id}")

            if (
                pointer.line_start is not None
                and pointer.line_end is not None
                and pointer.line_end < pointer.line_start
            ):
                errors.append(f"line_end cannot be before line_start for {pointer_id}")

            for related_pointer_id in pointer.related_pointer_ids:
                if related_pointer_id not in registry.pointers:
                    errors.append(
                        f"Pointer {pointer_id} relates to missing pointer "
                        f"{related_pointer_id}"
                    )

        return errors

    def scan_python_file(
        self,
        registry: PointerRegistryRecord,
        file_path: str,
        owner_agent: str | None = "developer_agent",
    ) -> list[PointerRecord]:
        """
        Read a Python file and create pointer candidates for classes/functions.

        This is read-only.
        It does not modify the scanned Python file.
        """
        absolute_path = Path(file_path)

        if not absolute_path.is_absolute():
            absolute_path = Path(registry.project_path) / file_path

        if not absolute_path.exists():
            raise FileNotFoundError(f"File does not exist: {absolute_path}")

        source = absolute_path.read_text(encoding="utf-8")
        tree = ast.parse(source)

        created: list[PointerRecord] = []

        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                created.append(
                    self.create_pointer(
                        registry=registry,
                        file_path=str(absolute_path),
                        target_type="class",
                        target_name=node.name,
                        anchor_id=f"class:{node.name}",
                        line_start=getattr(node, "lineno", None),
                        line_end=getattr(node, "end_lineno", None),
                        purpose=f"Class pointer for {node.name}.",
                        owner_agent=owner_agent,
                        metadata={"source": "python_ast"},
                    )
                )

            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                created.append(
                    self.create_pointer(
                        registry=registry,
                        file_path=str(absolute_path),
                        target_type="function",
                        target_name=node.name,
                        anchor_id=f"function:{node.name}",
                        line_start=getattr(node, "lineno", None),
                        line_end=getattr(node, "end_lineno", None),
                        purpose=f"Function pointer for {node.name}.",
                        owner_agent=owner_agent,
                        metadata={"source": "python_ast"},
                    )
                )

        return created

    def save_registry(self, registry: PointerRegistryRecord) -> str:
        errors = self.validate_registry(registry)
        if errors:
            raise ValueError("; ".join(errors))

        registry_path = self._registry_file_path(registry.registry_id)
        atomic_write_json(registry_path, registry)
        self._update_index(registry, registry_path)
        return str(registry_path)

    def load_registry(self, registry_id: str) -> PointerRegistryRecord:
        data = json.loads(self._registry_file_path(registry_id).read_text(encoding="utf-8"))
        return self._record_from_dict(data)

    def list_registries(self) -> list[dict[str, Any]]:
        if not self.index_path.exists():
            return []

        data = json.loads(self.index_path.read_text(encoding="utf-8"))
        return list(data.get("registries", []))

    def _registry_file_path(self, registry_id: str) -> Path:
        return self.storage_dir / f"{registry_id}.json"

    def _update_index(
        self,
        registry: PointerRegistryRecord,
        registry_path: Path,
    ) -> None:
        index = {"registries": []}

        if self.index_path.exists():
            index = json.loads(self.index_path.read_text(encoding="utf-8"))

        entries = [
            item
            for item in index.get("registries", [])
            if item.get("registry_id") != registry.registry_id
        ]

        entries.append(
            {
                "registry_id": registry.registry_id,
                "workflow_id": registry.workflow_id,
                "project_path": registry.project_path,
                "status": registry.status,
                "pointer_count": len(registry.pointers),
                "path": str(registry_path),
                "created_at": registry.created_at,
                "updated_at": registry.updated_at,
            }
        )

        index["registries"] = sorted(entries, key=lambda item: item["created_at"])
        atomic_write_json(self.index_path, index)

    def _record_from_dict(self, data: dict[str, Any]) -> PointerRegistryRecord:
        pointers = {
            pointer_id: PointerRecord(**pointer_data)
            for pointer_id, pointer_data in data.get("pointers", {}).items()
        }

        return PointerRegistryRecord(
            registry_id=data["registry_id"],
            workflow_id=data["workflow_id"],
            project_path=data["project_path"],
            status=data["status"],
            pointers=pointers,
            created_at=data["created_at"],
            updated_at=data["updated_at"],
        )

    def _get_pointer_or_raise(
        self,
        registry: PointerRegistryRecord,
        pointer_id: str,
    ) -> PointerRecord:
        if pointer_id not in registry.pointers:
            raise ValueError(f"Pointer does not exist: {pointer_id}")

        return registry.pointers[pointer_id]

    def _validate_target_type(self, target_type: str) -> None:
        if target_type not in VALID_TARGET_TYPES:
            raise ValueError(
                f"Invalid target_type: {target_type}. "
                f"Expected one of: {sorted(VALID_TARGET_TYPES)}"
            )

    def _validate_pointer_status(self, status: str) -> None:
        if status not in VALID_POINTER_STATUSES:
            raise ValueError(
                f"Invalid status: {status}. "
                f"Expected one of: {sorted(VALID_POINTER_STATUSES)}"
            )

    def _validate_validation_status(self, status: str) -> None:
        if status not in VALID_VALIDATION_STATUSES:
            raise ValueError(
                f"Invalid validation_status: {status}. "
                f"Expected one of: {sorted(VALID_VALIDATION_STATUSES)}"
            )

    def _validate_line_range(
        self,
        line_start: int | None,
        line_end: int | None,
    ) -> None:
        if line_start is not None and line_start < 1:
            raise ValueError("line_start must be >= 1")

        if line_end is not None and line_end < 1:
            raise ValueError("line_end must be >= 1")

        if line_start is not None and line_end is not None and line_end < line_start:
            raise ValueError("line_end cannot be before line_start")


def _demo() -> None:
    registry_store = PointerRegistry()
    registry = registry_store.create_registry(
        workflow_id="workflow_demo",
        project_path="/workspace/private-ai-agent",
    )

    pointer = registry_store.create_pointer(
        registry=registry,
        file_path="orchestrator/execution_loop.py",
        target_type="function",
        target_name="run",
        anchor_id="function:run",
        line_start=1,
        line_end=1,
        purpose="Demo pointer for the execution loop run function.",
        task_id="task_demo",
        subtask_id="node_demo",
        graph_id="graph_demo",
        node_id="node_demo",
        owner_agent="developer_agent",
    )

    registry_store.add_report(
        registry=registry,
        pointer_id=pointer.pointer_id,
        report_path="/workspace/private-ai-agent/reports/demo_pointer_report.md",
    )

    summary = registry_store.summarize_registry(registry)
    path = registry_store.save_registry(registry)

    print("=== POINTER REGISTRY DEMO ===")
    print(f"Registry ID: {registry.registry_id}")
    print(f"Path: {path}")
    print(f"Pointer ID: {pointer.pointer_id}")
    print(f"Pointer count: {summary['pointer_count']}")
    print(f"Validation errors: {len(summary['validation_errors'])}")


if __name__ == "__main__":
    _demo()
