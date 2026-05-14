from __future__ import annotations

import json
import sqlite3
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path


DB_PATH = Path("/workspace/private-ai-agent/memory/sqlite/agent.db")


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:16]}"


@dataclass
class MemoryResult:
    status: str
    message: str
    data: dict | list | None = None


class SQLiteMemory:
    def __init__(self, db_path: Path = DB_PATH) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.init_db()

    def connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def init_db(self) -> None:
        with self.connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS projects (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    root_path TEXT NOT NULL,
                    framework TEXT,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS project_files (
                    id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL,
                    path TEXT NOT NULL,
                    purpose TEXT,
                    last_seen TEXT NOT NULL,
                    FOREIGN KEY(project_id) REFERENCES projects(id)
                );

                CREATE TABLE IF NOT EXISTS tasks (
                    id TEXT PRIMARY KEY,
                    project_id TEXT,
                    user_goal TEXT NOT NULL,
                    status TEXT NOT NULL,
                    risk_level TEXT,
                    created_at TEXT NOT NULL,
                    completed_at TEXT,
                    FOREIGN KEY(project_id) REFERENCES projects(id)
                );

                CREATE TABLE IF NOT EXISTS actions (
                    id TEXT PRIMARY KEY,
                    task_id TEXT,
                    tool_name TEXT NOT NULL,
                    command TEXT,
                    result_summary TEXT,
                    risk_level TEXT,
                    approved INTEGER DEFAULT 0,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(task_id) REFERENCES tasks(id)
                );

                CREATE TABLE IF NOT EXISTS findings (
                    id TEXT PRIMARY KEY,
                    project_id TEXT,
                    title TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    affected_asset TEXT,
                    evidence_json TEXT,
                    recommendation_json TEXT,
                    status TEXT DEFAULT 'open',
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(project_id) REFERENCES projects(id)
                );

                CREATE TABLE IF NOT EXISTS workflows (
                    id TEXT PRIMARY KEY,
                    project_id TEXT,
                    name TEXT NOT NULL,
                    workflow_yaml TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(project_id) REFERENCES projects(id)
                );

                CREATE TABLE IF NOT EXISTS decisions (
                    id TEXT PRIMARY KEY,
                    task_id TEXT,
                    title TEXT NOT NULL,
                    decision TEXT NOT NULL,
                    reason TEXT,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(task_id) REFERENCES tasks(id)
                );
                """
            )

    def create_project(self, name: str, root_path: str, framework: str | None = None) -> MemoryResult:
        project_id = new_id("project")

        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO projects (id, name, root_path, framework, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (project_id, name, root_path, framework, utc_now()),
            )

        return MemoryResult("success", "Project created.", {"project_id": project_id})

    def add_project_file(self, project_id: str, path: str, purpose: str | None = None) -> MemoryResult:
        file_id = new_id("file")

        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO project_files (id, project_id, path, purpose, last_seen)
                VALUES (?, ?, ?, ?, ?)
                """,
                (file_id, project_id, path, purpose, utc_now()),
            )

        return MemoryResult("success", "Project file saved.", {"file_id": file_id})

    def create_task(self, user_goal: str, project_id: str | None = None, risk_level: str | None = None) -> MemoryResult:
        task_id = new_id("task")

        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO tasks (id, project_id, user_goal, status, risk_level, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (task_id, project_id, user_goal, "open", risk_level, utc_now()),
            )

        return MemoryResult("success", "Task created.", {"task_id": task_id})

    def complete_task(self, task_id: str) -> MemoryResult:
        with self.connect() as conn:
            conn.execute(
                """
                UPDATE tasks
                SET status = ?, completed_at = ?
                WHERE id = ?
                """,
                ("completed", utc_now(), task_id),
            )

        return MemoryResult("success", "Task completed.", {"task_id": task_id})

    def add_action(
        self,
        tool_name: str,
        command: str | None = None,
        result_summary: str | None = None,
        task_id: str | None = None,
        risk_level: str | None = None,
        approved: bool = False,
    ) -> MemoryResult:
        action_id = new_id("action")

        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO actions
                (id, task_id, tool_name, command, result_summary, risk_level, approved, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    action_id,
                    task_id,
                    tool_name,
                    command,
                    result_summary,
                    risk_level,
                    1 if approved else 0,
                    utc_now(),
                ),
            )

        return MemoryResult("success", "Action saved.", {"action_id": action_id})

    def add_finding(
        self,
        title: str,
        severity: str,
        project_id: str | None = None,
        affected_asset: str | None = None,
        evidence: dict | None = None,
        recommendation: dict | None = None,
        status: str = "open",
    ) -> MemoryResult:
        finding_id = new_id("finding")

        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO findings
                (id, project_id, title, severity, affected_asset, evidence_json, recommendation_json, status, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    finding_id,
                    project_id,
                    title,
                    severity,
                    affected_asset,
                    json.dumps(evidence or {}, ensure_ascii=False),
                    json.dumps(recommendation or {}, ensure_ascii=False),
                    status,
                    utc_now(),
                ),
            )

        return MemoryResult("success", "Finding saved.", {"finding_id": finding_id})

    def add_workflow(self, name: str, workflow_yaml: str, project_id: str | None = None) -> MemoryResult:
        workflow_id = new_id("workflow")

        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO workflows (id, project_id, name, workflow_yaml, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (workflow_id, project_id, name, workflow_yaml, utc_now()),
            )

        return MemoryResult("success", "Workflow saved.", {"workflow_id": workflow_id})

    def add_decision(self, title: str, decision: str, reason: str | None = None, task_id: str | None = None) -> MemoryResult:
        decision_id = new_id("decision")

        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO decisions (id, task_id, title, decision, reason, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (decision_id, task_id, title, decision, reason, utc_now()),
            )

        return MemoryResult("success", "Decision saved.", {"decision_id": decision_id})

    def table_counts(self) -> MemoryResult:
        tables = [
            "projects",
            "project_files",
            "tasks",
            "actions",
            "findings",
            "workflows",
            "decisions",
        ]

        counts = {}

        with self.connect() as conn:
            for table in tables:
                row = conn.execute(f"SELECT COUNT(*) AS c FROM {table}").fetchone()
                counts[table] = row["c"]

        return MemoryResult("success", "Counts loaded.", counts)


if __name__ == "__main__":
    memory = SQLiteMemory()

    project = memory.create_project(
        name="private-ai-agent",
        root_path="/workspace/private-ai-agent",
        framework="Python",
    )

    project_id = project.data["project_id"]

    memory.add_project_file(
        project_id=project_id,
        path="/workspace/private-ai-agent/orchestrator/policy_engine.py",
        purpose="Policy enforcement engine",
    )

    task = memory.create_task(
        project_id=project_id,
        user_goal="Create initial memory database",
        risk_level="low",
    )

    task_id = task.data["task_id"]

    memory.add_action(
        task_id=task_id,
        tool_name="memory",
        command="init_db",
        result_summary="SQLite database initialized.",
        risk_level="low",
        approved=True,
    )

    memory.add_finding(
        project_id=project_id,
        title="Test finding",
        severity="info",
        affected_asset="/workspace/private-ai-agent",
        evidence={"test": True},
        recommendation={"action": "none"},
        status="closed",
    )

    memory.add_workflow(
        project_id=project_id,
        name="test_workflow",
        workflow_yaml="workflow:\n  name: test\n",
    )

    memory.add_decision(
        task_id=task_id,
        title="Use SQLite first",
        decision="SQLite will be used for v0.1 memory.",
        reason="Simple, local, no external service needed.",
    )

    memory.complete_task(task_id)

    result = memory.table_counts()

    print("DATABASE:", DB_PATH)
    print("STATUS:", result.status)
    print("MESSAGE:", result.message)
    print("COUNTS:")
    for table, count in result.data.items():
        print(f"- {table}: {count}")
