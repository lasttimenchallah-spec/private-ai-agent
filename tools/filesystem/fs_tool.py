from __future__ import annotations

import json
import shutil
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from pathlib import Path

from orchestrator.policy_engine import PolicyEngine


LOG_PATH = Path("/workspace/private-ai-agent/logs/filesystem_actions.log")


@dataclass
class FileResult:
    action: str
    path: str
    status: str
    reason: str
    content: str | None = None


class FileSystemTool:
    def __init__(self) -> None:
        self.policy_engine = PolicyEngine()

    def _check_path(self, path: str) -> tuple[bool, str]:
        decision = self.policy_engine.check_path(path)

        if decision.status != "allowed":
            return False, decision.reason

        return True, decision.reason

    def _log(self, result: FileResult) -> None:
        LOG_PATH.parent.mkdir(parents=True, exist_ok=True)

        event = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            **asdict(result),
        }

        with LOG_PATH.open("a", encoding="utf-8") as f:
            f.write(json.dumps(event, ensure_ascii=False) + "\n")

    def list_dir(self, path: str) -> FileResult:
        allowed, reason = self._check_path(path)

        if not allowed:
            result = FileResult("list_dir", path, "blocked", reason)
            self._log(result)
            return result

        p = Path(path)

        if not p.exists():
            result = FileResult("list_dir", path, "error", "Path does not exist.")
            self._log(result)
            return result

        if not p.is_dir():
            result = FileResult("list_dir", path, "error", "Path is not a directory.")
            self._log(result)
            return result

        items = sorted([item.name for item in p.iterdir()])

        result = FileResult(
            action="list_dir",
            path=path,
            status="success",
            reason="Directory listed.",
            content="\n".join(items),
        )
        self._log(result)
        return result

    def create_dir(self, path: str) -> FileResult:
        allowed, reason = self._check_path(path)

        if not allowed:
            result = FileResult("create_dir", path, "blocked", reason)
            self._log(result)
            return result

        p = Path(path)
        p.mkdir(parents=True, exist_ok=True)

        result = FileResult(
            action="create_dir",
            path=path,
            status="success",
            reason="Directory created.",
        )
        self._log(result)
        return result

    def read_file(self, path: str, max_chars: int = 20000) -> FileResult:
        allowed, reason = self._check_path(path)

        if not allowed:
            result = FileResult("read_file", path, "blocked", reason)
            self._log(result)
            return result

        p = Path(path)

        if not p.exists():
            result = FileResult("read_file", path, "error", "File does not exist.")
            self._log(result)
            return result

        if not p.is_file():
            result = FileResult("read_file", path, "error", "Path is not a file.")
            self._log(result)
            return result

        content = p.read_text(encoding="utf-8", errors="replace")[:max_chars]

        result = FileResult(
            action="read_file",
            path=path,
            status="success",
            reason="File read.",
            content=content,
        )
        self._log(result)
        return result

    def write_file(self, path: str, content: str) -> FileResult:
        allowed, reason = self._check_path(path)

        if not allowed:
            result = FileResult("write_file", path, "blocked", reason)
            self._log(result)
            return result

        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")

        result = FileResult(
            action="write_file",
            path=path,
            status="success",
            reason="File written.",
        )
        self._log(result)
        return result

    def append_file(self, path: str, content: str) -> FileResult:
        allowed, reason = self._check_path(path)

        if not allowed:
            result = FileResult("append_file", path, "blocked", reason)
            self._log(result)
            return result

        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)

        with p.open("a", encoding="utf-8") as f:
            f.write(content)

        result = FileResult(
            action="append_file",
            path=path,
            status="success",
            reason="Content appended.",
        )
        self._log(result)
        return result

    def replace_text(self, path: str, old: str, new: str) -> FileResult:
        allowed, reason = self._check_path(path)

        if not allowed:
            result = FileResult("replace_text", path, "blocked", reason)
            self._log(result)
            return result

        p = Path(path)

        if not p.exists() or not p.is_file():
            result = FileResult("replace_text", path, "error", "File does not exist.")
            self._log(result)
            return result

        content = p.read_text(encoding="utf-8", errors="replace")

        if old not in content:
            result = FileResult("replace_text", path, "error", "Text not found.")
            self._log(result)
            return result

        updated = content.replace(old, new)
        p.write_text(updated, encoding="utf-8")

        result = FileResult(
            action="replace_text",
            path=path,
            status="success",
            reason="Text replaced.",
        )
        self._log(result)
        return result

    def delete_file(self, path: str, approved: bool = False) -> FileResult:
        allowed, reason = self._check_path(path)

        if not allowed:
            result = FileResult("delete_file", path, "blocked", reason)
            self._log(result)
            return result

        if not approved:
            result = FileResult(
                action="delete_file",
                path=path,
                status="approval_required",
                reason="Deleting files requires approval.",
            )
            self._log(result)
            return result

        p = Path(path)

        if not p.exists():
            result = FileResult("delete_file", path, "error", "File does not exist.")
            self._log(result)
            return result

        if not p.is_file():
            result = FileResult("delete_file", path, "error", "Path is not a file.")
            self._log(result)
            return result

        p.unlink()

        result = FileResult(
            action="delete_file",
            path=path,
            status="success",
            reason="File deleted.",
        )
        self._log(result)
        return result

    def delete_dir(self, path: str, approved: bool = False) -> FileResult:
        allowed, reason = self._check_path(path)

        if not allowed:
            result = FileResult("delete_dir", path, "blocked", reason)
            self._log(result)
            return result

        if not approved:
            result = FileResult(
                action="delete_dir",
                path=path,
                status="approval_required",
                reason="Deleting directories requires approval.",
            )
            self._log(result)
            return result

        p = Path(path)

        if not p.exists():
            result = FileResult("delete_dir", path, "error", "Directory does not exist.")
            self._log(result)
            return result

        if not p.is_dir():
            result = FileResult("delete_dir", path, "error", "Path is not a directory.")
            self._log(result)
            return result

        shutil.rmtree(p)

        result = FileResult(
            action="delete_dir",
            path=path,
            status="success",
            reason="Directory deleted.",
        )
        self._log(result)
        return result

    def search_text(self, root: str, query: str, max_results: int = 50) -> FileResult:
        allowed, reason = self._check_path(root)

        if not allowed:
            result = FileResult("search_text", root, "blocked", reason)
            self._log(result)
            return result

        root_path = Path(root)

        if not root_path.exists() or not root_path.is_dir():
            result = FileResult("search_text", root, "error", "Root path is not a directory.")
            self._log(result)
            return result

        matches: list[str] = []

        ignored_suffixes = {
            ".png", ".jpg", ".jpeg", ".gif", ".webp",
            ".zip", ".tar", ".gz", ".bin", ".sqlite", ".db"
        }

        for file in root_path.rglob("*"):
            if len(matches) >= max_results:
                break

            if not file.is_file():
                continue

            if file.suffix.lower() in ignored_suffixes:
                continue

            try:
                text = file.read_text(encoding="utf-8", errors="replace")
            except Exception:
                continue

            if query.lower() in text.lower():
                matches.append(str(file))

        result = FileResult(
            action="search_text",
            path=root,
            status="success",
            reason="Search completed.",
            content="\n".join(matches),
        )
        self._log(result)
        return result


if __name__ == "__main__":
    fs = FileSystemTool()

    test_dir = "/workspace/private-ai-agent/tmp/fs_tool_test"
    test_file = f"{test_dir}/example.txt"

    tests = [
        fs.create_dir(test_dir),
        fs.list_dir("/workspace/private-ai-agent"),
        fs.write_file(test_file, "hello agent\n"),
        fs.read_file(test_file),
        fs.append_file(test_file, "second line\n"),
        fs.replace_text(test_file, "hello", "hello private-ai-agent"),
        fs.read_file(test_file),
        fs.search_text("/workspace/private-ai-agent", "private-ai-agent"),
        fs.delete_file(test_file),
        fs.delete_file(test_file, approved=True),
        fs.delete_dir(test_dir),
        fs.delete_dir(test_dir, approved=True),
        fs.read_file("/root/.ssh/id_ed25519"),
    ]

    for result in tests:
        print("=" * 60)
        print(f"ACTION: {result.action}")
        print(f"PATH: {result.path}")
        print(f"STATUS: {result.status}")
        print(f"REASON: {result.reason}")
        if result.content:
            print("CONTENT:")
            print(result.content[:1000])
