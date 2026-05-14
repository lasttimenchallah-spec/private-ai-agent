from __future__ import annotations

import json
import shlex
import subprocess
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from pathlib import Path

from orchestrator.config import load_policy
from orchestrator.policy_engine import PolicyEngine


LOG_PATH = Path("/workspace/private-ai-agent/logs/terminal_commands.log")
UNKNOWN_COMMANDS_LOG = Path("/workspace/private-ai-agent/logs/unknown_commands_require_approval.log")


@dataclass
class TerminalResult:
    command: str
    cwd: str
    status: str
    return_code: int | None
    stdout: str
    stderr: str
    reason: str
    matched_rule: str | None = None


class TerminalTool:
    def __init__(self) -> None:
        self.policy_engine = PolicyEngine()
        self.command_policy = load_policy("command_policy.yaml").get("terminal", {})

    def _command_prefix(self, command: str) -> str:
        try:
            parts = shlex.split(command)
            return parts[0] if parts else ""
        except Exception:
            return command.strip().split(" ")[0]

    def _matches_prefix(self, command: str, rules: list[str]) -> str | None:
        lowered = command.lower().strip()

        for rule in rules:
            rule_lower = rule.lower().strip()

            if lowered == rule_lower:
                return rule

            if lowered.startswith(rule_lower + " "):
                return rule

        return None

    def _matches_contains(self, command: str, rules: list[str]) -> str | None:
        lowered = command.lower().strip()

        for rule in rules:
            rule_lower = rule.lower().strip()

            if rule_lower in lowered:
                return rule

        return None

    def classify_command(self, command: str) -> tuple[str, str, str | None]:
        blocked_patterns = self.command_policy.get("blocked_patterns", [])
        approval_required = self.command_policy.get("approval_required", [])

        readonly_allowed = self.command_policy.get("readonly_allowed", [])
        developer_allowed = self.command_policy.get("developer_allowed", [])
        scanner_allowed = self.command_policy.get("scanner_allowed", [])

        allowed_all = readonly_allowed + developer_allowed + scanner_allowed

        blocked_match = self._matches_contains(command, blocked_patterns)
        if blocked_match:
            return (
                "blocked",
                "Command matches blocked pattern.",
                blocked_match,
            )

        approval_match = self._matches_prefix(command, approval_required)
        if approval_match:
            return (
                "approval_required",
                "Command matches approval-required rule.",
                approval_match,
            )

        allowed_match = self._matches_prefix(command, allowed_all)
        if allowed_match:
            return (
                "allowed",
                "Command matches allowed command rule.",
                allowed_match,
            )

        prefix = self._command_prefix(command)
        self._log_unknown_command(command, prefix)

        return (
            "approval_required",
            "Unknown command. Automatically classified as approval-required.",
            prefix,
        )

    def _log_unknown_command(self, command: str, prefix: str) -> None:
        UNKNOWN_COMMANDS_LOG.parent.mkdir(parents=True, exist_ok=True)

        event = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "command": command,
            "suggested_approval_rule": prefix,
            "status": "approval_required",
        }

        with UNKNOWN_COMMANDS_LOG.open("a", encoding="utf-8") as f:
            f.write(json.dumps(event, ensure_ascii=False) + "\n")

    def _log_result(self, result: TerminalResult) -> None:
        LOG_PATH.parent.mkdir(parents=True, exist_ok=True)

        event = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            **asdict(result),
        }

        with LOG_PATH.open("a", encoding="utf-8") as f:
            f.write(json.dumps(event, ensure_ascii=False) + "\n")

    def run(self, command: str, cwd: str = "/workspace/private-ai-agent", timeout: int = 60) -> TerminalResult:
        path_decision = self.policy_engine.check_path(cwd)

        if path_decision.status != "allowed":
            result = TerminalResult(
                command=command,
                cwd=cwd,
                status="blocked",
                return_code=None,
                stdout="",
                stderr="",
                reason=f"Working directory blocked: {path_decision.reason}",
                matched_rule=path_decision.matched_rule,
            )
            self._log_result(result)
            return result

        command_status, reason, matched_rule = self.classify_command(command)

        if command_status == "blocked":
            result = TerminalResult(
                command=command,
                cwd=cwd,
                status="blocked",
                return_code=None,
                stdout="",
                stderr="",
                reason=reason,
                matched_rule=matched_rule,
            )
            self._log_result(result)
            return result

        if command_status == "approval_required":
            result = TerminalResult(
                command=command,
                cwd=cwd,
                status="approval_required",
                return_code=None,
                stdout="",
                stderr="",
                reason=reason,
                matched_rule=matched_rule,
            )
            self._log_result(result)
            return result

        try:
            args = shlex.split(command)

            completed = subprocess.run(
                args,
                cwd=cwd,
                capture_output=True,
                text=True,
                timeout=timeout,
                check=False,
            )

            result = TerminalResult(
                command=command,
                cwd=cwd,
                status="executed",
                return_code=completed.returncode,
                stdout=completed.stdout[-8000:],
                stderr=completed.stderr[-8000:],
                reason="Command executed.",
                matched_rule=matched_rule,
            )

        except subprocess.TimeoutExpired:
            result = TerminalResult(
                command=command,
                cwd=cwd,
                status="timeout",
                return_code=None,
                stdout="",
                stderr="",
                reason=f"Command timed out after {timeout} seconds.",
                matched_rule=matched_rule,
            )

        except Exception as exc:
            result = TerminalResult(
                command=command,
                cwd=cwd,
                status="error",
                return_code=None,
                stdout="",
                stderr=str(exc),
                reason="Command execution failed.",
                matched_rule=matched_rule,
            )

        self._log_result(result)
        return result


if __name__ == "__main__":
    tool = TerminalTool()

    tests = [
        "pwd",
        "ls -la /workspace/private-ai-agent",
        "python --version",
        "sudo apt install nginx",
        "rm -rf /",
        "whoami",
    ]

    for command in tests:
        result = tool.run(command)
        print("=" * 60)
        print(f"COMMAND: {result.command}")
        print(f"STATUS: {result.status}")
        print(f"RETURN CODE: {result.return_code}")
        print(f"REASON: {result.reason}")
        print(f"MATCHED RULE: {result.matched_rule}")
        if result.stdout:
            print("STDOUT:")
            print(result.stdout)
        if result.stderr:
            print("STDERR:")
            print(result.stderr)
