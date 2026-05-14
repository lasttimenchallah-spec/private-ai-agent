from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from pathlib import Path

from orchestrator.policy_engine import PolicyEngine


LOG_PATH = Path("/workspace/private-ai-agent/logs/git_actions.log")


@dataclass
class GitResult:
    action: str
    repo_path: str
    status: str
    reason: str
    stdout: str = ""
    stderr: str = ""
    return_code: int | None = None


class GitTool:
    def __init__(self) -> None:
        self.policy_engine = PolicyEngine()

    def _log(self, result: GitResult) -> None:
        LOG_PATH.parent.mkdir(parents=True, exist_ok=True)

        event = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            **asdict(result),
        }

        with LOG_PATH.open("a", encoding="utf-8") as f:
            f.write(json.dumps(event, ensure_ascii=False) + "\n")

    def _check_repo_path(self, repo_path: str) -> tuple[bool, str]:
        decision = self.policy_engine.check_path(repo_path)

        if decision.status != "allowed":
            return False, decision.reason

        return True, decision.reason

    def _run_git(self, repo_path: str, args: list[str], action: str, timeout: int = 60) -> GitResult:
        allowed, reason = self._check_repo_path(repo_path)

        if not allowed:
            result = GitResult(
                action=action,
                repo_path=repo_path,
                status="blocked",
                reason=reason,
            )
            self._log(result)
            return result

        repo = Path(repo_path)

        if not repo.exists() or not repo.is_dir():
            result = GitResult(
                action=action,
                repo_path=repo_path,
                status="error",
                reason="Repository path does not exist or is not a directory.",
            )
            self._log(result)
            return result

        try:
            completed = subprocess.run(
                ["git", *args],
                cwd=repo_path,
                capture_output=True,
                text=True,
                timeout=timeout,
                check=False,
            )

            result = GitResult(
                action=action,
                repo_path=repo_path,
                status="success" if completed.returncode == 0 else "error",
                reason="Git command executed.",
                stdout=completed.stdout[-10000:],
                stderr=completed.stderr[-10000:],
                return_code=completed.returncode,
            )

        except subprocess.TimeoutExpired:
            result = GitResult(
                action=action,
                repo_path=repo_path,
                status="timeout",
                reason=f"Git command timed out after {timeout} seconds.",
            )

        except Exception as exc:
            result = GitResult(
                action=action,
                repo_path=repo_path,
                status="error",
                reason=str(exc),
            )

        self._log(result)
        return result

    def init_repo(self, repo_path: str) -> GitResult:
        return self._run_git(repo_path, ["init"], "init_repo")

    def status(self, repo_path: str) -> GitResult:
        return self._run_git(repo_path, ["status", "--short"], "status")

    def diff(self, repo_path: str) -> GitResult:
        return self._run_git(repo_path, ["diff"], "diff")

    def current_branch(self, repo_path: str) -> GitResult:
        return self._run_git(repo_path, ["branch", "--show-current"], "current_branch")

    def recent_commits(self, repo_path: str, limit: int = 5) -> GitResult:
        return self._run_git(
            repo_path,
            ["log", f"-{limit}", "--oneline"],
            "recent_commits",
        )

    def create_branch(self, repo_path: str, branch_name: str) -> GitResult:
        safe_branch = branch_name.strip().replace(" ", "-")

        if not safe_branch:
            result = GitResult(
                action="create_branch",
                repo_path=repo_path,
                status="error",
                reason="Branch name is empty.",
            )
            self._log(result)
            return result

        return self._run_git(
            repo_path,
            ["checkout", "-b", safe_branch],
            "create_branch",
        )


if __name__ == "__main__":
    tool = GitTool()
    repo = "/workspace/private-ai-agent"

    tests = [
        tool.status(repo),
        tool.current_branch(repo),
        tool.recent_commits(repo),
        tool.diff(repo),
        tool.status("/root/.ssh"),
    ]

    for result in tests:
        print("=" * 60)
        print(f"ACTION: {result.action}")
        print(f"REPO: {result.repo_path}")
        print(f"STATUS: {result.status}")
        print(f"REASON: {result.reason}")
        print(f"RETURN CODE: {result.return_code}")
        if result.stdout:
            print("STDOUT:")
            print(result.stdout)
        if result.stderr:
            print("STDERR:")
            print(result.stderr)
