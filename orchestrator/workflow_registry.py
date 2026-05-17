from __future__ import annotations

import json
import uuid
from dataclasses import dataclass, asdict, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


AGENT_HOME = Path("/workspace/private-ai-agent")
WORKFLOWS_DIR = AGENT_HOME / "workflows" / "generated"
WORKFLOW_INDEX = AGENT_HOME / "workflows" / "registry.json"


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def new_workflow_id() -> str:
    return f"workflow_{uuid.uuid4().hex[:16]}"


@dataclass
class WorkflowEvent:
    timestamp: str
    event_type: str
    agent: str | None
    status: str
    summary: str
    data: dict[str, Any] = field(default_factory=dict)


@dataclass
class WorkflowRecord:
    workflow_id: str
    task: str
    project_path: str
    status: str
    created_at: str
    updated_at: str
    agents: list[str] = field(default_factory=list)
    reports: list[str] = field(default_factory=list)
    files_touched: list[str] = field(default_factory=list)
    models_used: list[dict[str, Any]] = field(default_factory=list)
    events: list[WorkflowEvent] = field(default_factory=list)


class WorkflowRegistry:
    def __init__(self) -> None:
        WORKFLOWS_DIR.mkdir(parents=True, exist_ok=True)
        WORKFLOW_INDEX.parent.mkdir(parents=True, exist_ok=True)

    def _workflow_path(self, workflow_id: str) -> Path:
        return WORKFLOWS_DIR / f"{workflow_id}.json"

    def _load_index(self) -> dict:
        if not WORKFLOW_INDEX.exists():
            return {"workflows": []}

        return json.loads(WORKFLOW_INDEX.read_text(encoding="utf-8"))

    def _save_index(self, index: dict) -> None:
        WORKFLOW_INDEX.write_text(
            json.dumps(index, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    def create_workflow(self, task: str, project_path: str) -> WorkflowRecord:
        workflow = WorkflowRecord(
            workflow_id=new_workflow_id(),
            task=task,
            project_path=project_path,
            status="created",
            created_at=utc_now(),
            updated_at=utc_now(),
        )

        workflow.events.append(
            WorkflowEvent(
                timestamp=utc_now(),
                event_type="workflow_created",
                agent=None,
                status="success",
                summary="Workflow record created.",
            )
        )

        self.save_workflow(workflow)

        index = self._load_index()
        index["workflows"].append(
            {
                "workflow_id": workflow.workflow_id,
                "task": workflow.task,
                "project_path": workflow.project_path,
                "status": workflow.status,
                "path": str(self._workflow_path(workflow.workflow_id)),
                "created_at": workflow.created_at,
            }
        )
        self._save_index(index)

        return workflow

    def save_workflow(self, workflow: WorkflowRecord) -> str:
        workflow.updated_at = utc_now()
        path = self._workflow_path(workflow.workflow_id)
        path.write_text(
            json.dumps(asdict(workflow), indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        return str(path)

    def add_event(
        self,
        workflow: WorkflowRecord,
        event_type: str,
        status: str,
        summary: str,
        agent: str | None = None,
        data: dict[str, Any] | None = None,
    ) -> WorkflowRecord:
        workflow.events.append(
            WorkflowEvent(
                timestamp=utc_now(),
                event_type=event_type,
                agent=agent,
                status=status,
                summary=summary,
                data=data or {},
            )
        )

        if agent and agent not in workflow.agents:
            workflow.agents.append(agent)

        self.save_workflow(workflow)
        return workflow

    def add_report(self, workflow: WorkflowRecord, report_path: str) -> WorkflowRecord:
        if report_path not in workflow.reports:
            workflow.reports.append(report_path)
        self.save_workflow(workflow)
        return workflow

    def add_file_touched(self, workflow: WorkflowRecord, file_path: str) -> WorkflowRecord:
        if file_path not in workflow.files_touched:
            workflow.files_touched.append(file_path)
        self.save_workflow(workflow)
        return workflow

    def add_model_used(
        self,
        workflow: WorkflowRecord,
        agent: str,
        profile: str,
        model: str,
        provider: str,
        backend_type: str,
        selection_mode: str,
    ) -> WorkflowRecord:
        workflow.models_used.append(
            {
                "agent": agent,
                "profile": profile,
                "model": model,
                "provider": provider,
                "backend_type": backend_type,
                "selection_mode": selection_mode,
                "timestamp": utc_now(),
            }
        )
        self.save_workflow(workflow)
        return workflow

    def complete_workflow(self, workflow: WorkflowRecord, status: str = "completed") -> WorkflowRecord:
        workflow.status = status
        self.add_event(
            workflow,
            event_type="workflow_completed",
            agent=None,
            status=status,
            summary=f"Workflow marked as {status}.",
        )
        self._update_index_status(workflow)
        return workflow

    def _update_index_status(self, workflow: WorkflowRecord) -> None:
        index = self._load_index()

        for item in index.get("workflows", []):
            if item.get("workflow_id") == workflow.workflow_id:
                item["status"] = workflow.status
                item["updated_at"] = workflow.updated_at

        self._save_index(index)


if __name__ == "__main__":
    registry = WorkflowRegistry()

    workflow = registry.create_workflow(
        task="Test provider-agnostic workflow registry",
        project_path="/workspace/private-ai-agent",
    )

    registry.add_model_used(
        workflow,
        agent="workflow_registry",
        profile="fast_coder_current",
        model="qwen2.5-coder:7b",
        provider="ollama",
        backend_type="ollama",
        selection_mode="auto",
    )

    registry.add_event(
        workflow,
        event_type="test_event",
        agent="workflow_registry",
        status="success",
        summary="Workflow registry test event added.",
    )

    registry.complete_workflow(workflow)

    print("WORKFLOW ID:", workflow.workflow_id)
    print("WORKFLOW PATH:", registry._workflow_path(workflow.workflow_id))
    print("INDEX:", WORKFLOW_INDEX)
