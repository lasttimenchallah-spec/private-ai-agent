from __future__ import annotations

import argparse
from pathlib import Path

from agents.developer_agent.project_mapper import ProjectMapper
from agents.developer_agent.agent import DeveloperAgent
from tools.filesystem.fs_tool import FileSystemTool
from tools.git.git_tool import GitTool
from tools.llm.ollama_client import OllamaClient
from tools.memory.sqlite_memory import SQLiteMemory
from tools.terminal.executor import TerminalTool
from orchestrator.task_planner import TaskPlanner


AGENT_HOME = Path("/workspace/private-ai-agent")


class AgentCLI:
    def __init__(self) -> None:
        self.terminal = TerminalTool()
        self.filesystem = FileSystemTool()
        self.memory = SQLiteMemory()
        self.llm = OllamaClient()
        self.mapper = ProjectMapper()
        self.developer = DeveloperAgent()
        self.git = GitTool()
        self.task_planner = TaskPlanner()

    def status(self) -> None:
        print("=== PRIVATE AI AGENT STATUS ===")
        print(f"Agent home: {AGENT_HOME}")

        print("\n=== OLLAMA ===")
        health = self.llm.health()
        print(f"Status: {health.status}")
        print(f"Response: {health.response}")
        if health.error:
            print(f"Error: {health.error}")

        print("\n=== MEMORY ===")
        counts = self.memory.table_counts()
        print(f"Status: {counts.status}")
        print(counts.data)

        print("\n=== POLICY TEST ===")
        for command in ["pwd", "sudo apt install nginx", "rm -rf /", "whoami"]:
            decision = self.terminal.classify_command(command)
            print(f"{command} -> {decision}")

    def map_project(self, root_path: str, name: str | None = None) -> None:
        result = self.mapper.map_project(root_path=root_path, project_name=name)

        print("=== PROJECT MAP RESULT ===")
        print(f"Status: {result.status}")
        print(f"Root: {result.root_path}")
        print(f"Reason: {result.reason}")
        print(f"Map path: {result.map_path}")

        if result.status == "success" and result.data:
            project = result.data["project"]
            summary = result.data["summary"]

            memory_result = self.memory.create_project(
                name=project["name"],
                root_path=project["root_path"],
                framework=", ".join(summary.get("frameworks", [])) or None,
            )

            print("\n=== MEMORY SAVE ===")
            print(f"Status: {memory_result.status}")
            print(f"Message: {memory_result.message}")
            print(f"Data: {memory_result.data}")

            print("\n=== SUMMARY ===")
            print(f"Files indexed: {summary.get('total_files_indexed')}")
            print(f"Languages: {summary.get('languages')}")
            print(f"Frameworks: {summary.get('frameworks')}")
            print(f"Package managers: {summary.get('package_managers')}")

    def run_command(self, terminal_command: str, cwd: str) -> None:
        result = self.terminal.run(command=terminal_command, cwd=cwd)

        print("=== TERMINAL RESULT ===")
        print(f"Command: {result.command}")
        print(f"Status: {result.status}")
        print(f"Return code: {result.return_code}")
        print(f"Reason: {result.reason}")
        print(f"Matched rule: {result.matched_rule}")

        if result.stdout:
            print("\nSTDOUT:")
            print(result.stdout)

        if result.stderr:
            print("\nSTDERR:")
            print(result.stderr)

        self.memory.add_action(
            tool_name="terminal",
            command=terminal_command,
            result_summary=f"{result.status}: {result.reason}",
            risk_level="auto",
            approved=result.status == "executed",
        )

    def read_file(self, path: str) -> None:
        result = self.filesystem.read_file(path)

        print("=== FILE READ RESULT ===")
        print(f"Path: {result.path}")
        print(f"Status: {result.status}")
        print(f"Reason: {result.reason}")

        if result.content:
            print("\nCONTENT:")
            print(result.content)

    def write_file(self, path: str, content: str) -> None:
        result = self.filesystem.write_file(path, content)

        print("=== FILE WRITE RESULT ===")
        print(f"Path: {result.path}")
        print(f"Status: {result.status}")
        print(f"Reason: {result.reason}")

    def ask(self, prompt: str) -> None:
        task = self.memory.create_task(
            user_goal=prompt,
            project_id=None,
            risk_level="low",
        )
        task_id = task.data["task_id"] if task.data else None

        result = self.llm.generate(prompt)

        print("=== LLM RESULT ===")
        print(f"Status: {result.status}")
        print(f"Model: {result.model}")

        if result.error:
            print(f"Error: {result.error}")

        if result.response:
            print("\nRESPONSE:")
            print(result.response)

        self.memory.add_action(
            task_id=task_id,
            tool_name="ollama",
            command="generate",
            result_summary=result.status,
            risk_level="low",
            approved=True,
        )

        if task_id:
            self.memory.complete_task(task_id)


    def developer_plan(self, project_path: str, task: str) -> None:
        result = self.developer.create_development_plan(
            project_path=project_path,
            task=task,
        )

        print()
        print("=== DEVELOPER PLAN RESULT ===")
        print(f"Status: {result.status}")
        print(f"Reason: {result.reason}")
        print(f"Report: {result.report_path}")


    def task_plan(self, project_path: str, task: str) -> None:
        result = self.task_planner.create_task_breakdown(
            project_path=project_path,
            task=task,
        )

        print()
        print("=== TASK PLAN RESULT ===")
        print(f"Status: {result.status}")
        print(f"Reason: {result.reason}")
        print(f"Report: {result.report_path}")

    def git_status(self, repo: str) -> None:
        self._print_git_result(self.git.status(repo))

    def git_diff(self, repo: str) -> None:
        self._print_git_result(self.git.diff(repo))

    def git_branch(self, repo: str) -> None:
        self._print_git_result(self.git.current_branch(repo))

    def git_log(self, repo: str) -> None:
        self._print_git_result(self.git.recent_commits(repo))

    def git_new_branch(self, repo: str, branch_name: str) -> None:
        self._print_git_result(self.git.create_branch(repo, branch_name))

    def _print_git_result(self, result) -> None:
        print("=== GIT RESULT ===")
        print(f"Action: {result.action}")
        print(f"Repo: {result.repo_path}")
        print(f"Status: {result.status}")
        print(f"Reason: {result.reason}")
        print(f"Return code: {result.return_code}")

        if result.stdout:
            print("\nSTDOUT:")
            print(result.stdout)

        if result.stderr:
            print("\nSTDERR:")
            print(result.stderr)

        self.memory.add_action(
            tool_name="git",
            command=result.action,
            result_summary=f"{result.status}: {result.reason}",
            risk_level="low",
            approved=result.status == "success",
        )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="private-ai-agent",
        description="Private AI Agent CLI",
    )

    sub = parser.add_subparsers(dest="mode", required=True)

    sub.add_parser("status", help="Show agent status")

    cmd_map = sub.add_parser("map", help="Map a project directory")
    cmd_map.add_argument("root_path")
    cmd_map.add_argument("--name", default=None)

    cmd_run = sub.add_parser("cmd", help="Run a policy-checked terminal command")
    cmd_run.add_argument("terminal_command")
    cmd_run.add_argument("--cwd", default="/workspace/private-ai-agent")

    cmd_read = sub.add_parser("read", help="Read a file through filesystem tool")
    cmd_read.add_argument("path")

    cmd_write = sub.add_parser("write", help="Write a file through filesystem tool")
    cmd_write.add_argument("path")
    cmd_write.add_argument("content")

    cmd_ask = sub.add_parser("ask", help="Ask the local Ollama model")
    cmd_ask.add_argument("prompt")


    cmd_dev_plan = sub.add_parser("dev-plan", help="Create a structured developer plan")
    cmd_dev_plan.add_argument("--project", required=True)
    cmd_dev_plan.add_argument("--task", required=True)


    cmd_task_plan = sub.add_parser("task-plan", help="Create a structured task breakdown")
    cmd_task_plan.add_argument("--project", required=True)
    cmd_task_plan.add_argument("--task", required=True)

    cmd_git_status = sub.add_parser("git-status", help="Show git status")
    cmd_git_status.add_argument("--repo", default="/workspace/private-ai-agent")

    cmd_git_diff = sub.add_parser("git-diff", help="Show git diff")
    cmd_git_diff.add_argument("--repo", default="/workspace/private-ai-agent")

    cmd_git_branch = sub.add_parser("git-branch", help="Show current git branch")
    cmd_git_branch.add_argument("--repo", default="/workspace/private-ai-agent")

    cmd_git_log = sub.add_parser("git-log", help="Show recent git commits")
    cmd_git_log.add_argument("--repo", default="/workspace/private-ai-agent")

    cmd_git_new_branch = sub.add_parser("git-new-branch", help="Create and switch to a new git branch")
    cmd_git_new_branch.add_argument("branch_name")
    cmd_git_new_branch.add_argument("--repo", default="/workspace/private-ai-agent")

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    cli = AgentCLI()

    if args.mode == "status":
        cli.status()
    elif args.mode == "map":
        cli.map_project(args.root_path, args.name)
    elif args.mode == "cmd":
        cli.run_command(args.terminal_command, args.cwd)
    elif args.mode == "read":
        cli.read_file(args.path)
    elif args.mode == "write":
        cli.write_file(args.path, args.content)
    elif args.mode == "ask":
        cli.ask(args.prompt)
    elif args.mode == "dev-plan":
        cli.developer_plan(args.project, args.task)
    elif args.mode == "task-plan":
        cli.task_plan(args.project, args.task)
    elif args.mode == "git-status":
        cli.git_status(args.repo)
    elif args.mode == "git-diff":
        cli.git_diff(args.repo)
    elif args.mode == "git-branch":
        cli.git_branch(args.repo)
    elif args.mode == "git-log":
        cli.git_log(args.repo)
    elif args.mode == "git-new-branch":
        cli.git_new_branch(args.repo, args.branch_name)


if __name__ == "__main__":
    main()
