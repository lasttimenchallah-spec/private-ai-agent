from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, field, is_dataclass
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(
    os.environ.get("PRIVATE_AI_AGENT_ROOT", Path(__file__).resolve().parents[1])
).resolve()

AGENT_REGISTRY_PATH = PROJECT_ROOT / "agents" / "registry.json"
STRATEGY_REPORTS_DIR = PROJECT_ROOT / "reports" / "agent_strategies"

REQUIRED_AGENTS = [
    "anti_bot_agent",
    "anti_bot_resilience_agent",
    "approval_agent",
    "automation_agent",
    "browser_driver_agent",
    "developer_agent",
    "discovery_agent",
    "filesystem_agent",
    "git_agent",
    "infrastructure_agent",
    "mcp_agent",
    "memory_agent",
    "orchestrator_agent",
    "policy_agent",
    "report_agent",
    "research_agent",
    "security_agent",
    "task_manager_agent",
    "task_planner_agent",
    "terminal_agent",
    "vulnerability_agent",
]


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


@dataclass
class WorkflowStage:
    stage_id: str
    title: str
    description: str
    expected_output_type: str
    default_status: str = "pending"


@dataclass
class SubtaskTemplate:
    template_id: str
    task_type: str
    title: str
    description: str
    assigned_agent: str
    priority: int
    depends_on: list[str] = field(default_factory=list)
    expected_output: dict[str, Any] = field(default_factory=dict)
    pointer_strategy: str = "none_yet"
    context_strategy: str = "standard"
    output_strategy: str = "single_report"
    validation_method: str = "manual_review"


@dataclass
class PointerStrategy:
    strategy_id: str
    target_types: list[str]
    default_edit_policy: str
    description: str


@dataclass
class MemoryStrategy:
    memory_keys: list[str]
    retention_policy: str
    description: str


@dataclass
class ModelRoutingPreference:
    preferred_profiles: list[str]
    fallback_profiles: list[str]
    selection_levels: list[str]
    allow_manual_override: bool = True


@dataclass
class AgentStrategy:
    agent_name: str
    description: str
    supported_task_types: list[str]
    workflow_stages: list[WorkflowStage]
    subtask_templates: list[SubtaskTemplate]
    pointer_strategy: PointerStrategy
    memory_strategy: MemoryStrategy
    validation_methods: list[str]
    risk_profile: str
    model_routing: ModelRoutingPreference
    notes: list[str] = field(default_factory=list)


class AgentStrategyRegistry:
    """
    Agent-specific strategy registry.

    This is a planning/configuration layer only.

    It does not:
    - execute tasks
    - call models
    - edit files
    - run shell commands
    - approve work
    - bypass policy
    """

    def __init__(self) -> None:
        self.strategies = self._build_default_strategies()

    def list_agents(self) -> list[str]:
        return sorted(self.strategies.keys())

    def get_strategy(self, agent_name: str) -> AgentStrategy:
        return self.strategies.get(agent_name, self.strategies["default_agent"])

    def summarize_strategy(self, agent_name: str) -> dict[str, Any]:
        strategy = self.get_strategy(agent_name)
        return {
            "agent_name": strategy.agent_name,
            "description": strategy.description,
            "supported_task_types": strategy.supported_task_types,
            "workflow_stage_count": len(strategy.workflow_stages),
            "subtask_template_count": len(strategy.subtask_templates),
            "pointer_target_types": strategy.pointer_strategy.target_types,
            "validation_methods": strategy.validation_methods,
            "risk_profile": strategy.risk_profile,
            "preferred_model_profiles": strategy.model_routing.preferred_profiles,
            "selection_levels": strategy.model_routing.selection_levels,
            "notes": strategy.notes,
        }

    def suggest_subtasks(
        self,
        agent_name: str,
        task: str,
        workflow_id: str,
        project_path: str,
    ) -> list[dict[str, Any]]:
        """
        Convert an agent strategy into deterministic subtask dictionaries.

        This is what SubtaskManager can use later.
        No LLM call happens here.
        """
        strategy = self.get_strategy(agent_name)
        subtasks: list[dict[str, Any]] = []

        for template in strategy.subtask_templates:
            subtasks.append(
                {
                    "plan_key": template.template_id,
                    "task_type": template.task_type,
                    "title": template.title,
                    "description": template.description,
                    "assigned_agent": template.assigned_agent,
                    "priority": template.priority,
                    "depends_on": list(template.depends_on),
                    "expected_output": dict(template.expected_output),
                    "files_to_touch": [],
                    "input_context": {
                        "workflow_id": workflow_id,
                        "project_path": project_path,
                        "source_task": task,
                        "agent_strategy": strategy.agent_name,
                    },
                    "pointer_strategy": template.pointer_strategy,
                    "context_strategy": template.context_strategy,
                    "output_strategy": template.output_strategy,
                    "validation_method": template.validation_method,
                    "model_selection_mode": None,
                    "model_profile": None,
                    "model_provider": None,
                    "model_name": None,
                }
            )

        return subtasks

    def load_agents_registry_names(self) -> list[str]:
        """
        Load agents from agents/registry.json if possible.

        The file format may evolve, so this parser supports:
        - dict of agent_name -> metadata
        - {"agents": {...}}
        - {"agents": [...]}
        """
        if not AGENT_REGISTRY_PATH.exists():
            return list(REQUIRED_AGENTS)

        try:
            data = json.loads(AGENT_REGISTRY_PATH.read_text(encoding="utf-8"))
        except Exception:
            return list(REQUIRED_AGENTS)

        raw_agents: Any = data.get("agents", data) if isinstance(data, dict) else data

        if isinstance(raw_agents, dict):
            names = list(raw_agents.keys())
        elif isinstance(raw_agents, list):
            names = []
            for item in raw_agents:
                if isinstance(item, str):
                    names.append(item)
                elif isinstance(item, dict):
                    name = item.get("name") or item.get("agent_name") or item.get("id")
                    if name:
                        names.append(str(name))
        else:
            names = []

        agent_names = sorted(name for name in names if str(name).endswith("_agent"))
        return agent_names or list(REQUIRED_AGENTS)

    def coverage_report(self) -> dict[str, Any]:
        required = set(self.load_agents_registry_names())
        strategy_agents = set(self.strategies.keys()) - {"default_agent"}

        missing = sorted(required - strategy_agents)
        extra = sorted(strategy_agents - required)

        return {
            "required_agent_count": len(required),
            "strategy_agent_count": len(strategy_agents),
            "missing_agents": missing,
            "extra_agents": extra,
            "coverage_ok": not missing,
        }

    def export_strategy_report(self, agent_name: str) -> str:
        STRATEGY_REPORTS_DIR.mkdir(parents=True, exist_ok=True)

        strategy = self.get_strategy(agent_name)
        path = STRATEGY_REPORTS_DIR / f"{strategy.agent_name}_strategy.json"

        path.write_text(
            json.dumps(json_safe(strategy), indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

        return str(path)

    def export_all_strategy_reports(self) -> list[str]:
        return [
            self.export_strategy_report(agent_name)
            for agent_name in self.list_agents()
            if agent_name != "default_agent"
        ]

    def _build_default_strategies(self) -> dict[str, AgentStrategy]:
        strategies = {"default_agent": self._default_strategy()}

        for agent_name, definition in self._agent_definitions().items():
            strategies[agent_name] = self._make_strategy(agent_name, definition)

        return strategies

    def _model_routing(
        self,
        preferred_profiles: list[str],
        fallback_profiles: list[str] | None = None,
    ) -> ModelRoutingPreference:
        return ModelRoutingPreference(
            preferred_profiles=preferred_profiles,
            fallback_profiles=fallback_profiles or ["fast_coder_current"],
            selection_levels=["workflow", "agent", "task", "subtask"],
            allow_manual_override=True,
        )

    def _stage(self, stage_id: str, title: str, description: str, output: str) -> WorkflowStage:
        return WorkflowStage(
            stage_id=stage_id,
            title=title,
            description=description,
            expected_output_type=output,
        )

    def _template(
        self,
        template_id: str,
        task_type: str,
        title: str,
        description: str,
        assigned_agent: str,
        priority: int,
        depends_on: list[str] | None = None,
        output_type: str = "report",
        pointer_strategy: str = "none_yet",
        validation_method: str = "manual_review",
        context_strategy: str = "standard",
        output_strategy: str = "single_report",
    ) -> SubtaskTemplate:
        return SubtaskTemplate(
            template_id=template_id,
            task_type=task_type,
            title=title,
            description=description,
            assigned_agent=assigned_agent,
            priority=priority,
            depends_on=depends_on or [],
            expected_output={"type": output_type},
            pointer_strategy=pointer_strategy,
            validation_method=validation_method,
            context_strategy=context_strategy,
            output_strategy=output_strategy,
        )

    def _make_strategy(self, agent_name: str, definition: dict[str, Any]) -> AgentStrategy:
        stages = [
            self._stage(*stage)
            for stage in definition["stages"]
        ]

        templates = [
            self._template(
                template_id=item["id"],
                task_type=item.get("task_type", "subtask"),
                title=item["title"],
                description=item["description"],
                assigned_agent=item.get("assigned_agent", agent_name),
                priority=item.get("priority", 100),
                depends_on=item.get("depends_on", []),
                output_type=item.get("output_type", "report"),
                pointer_strategy=item.get("pointer_strategy", definition.get("pointer_strategy_id", "none_yet")),
                validation_method=item.get("validation_method", "manual_review"),
                context_strategy=item.get("context_strategy", "standard"),
                output_strategy=item.get("output_strategy", "single_report"),
            )
            for item in definition["templates"]
        ]

        return AgentStrategy(
            agent_name=agent_name,
            description=definition["description"],
            supported_task_types=definition["supported_task_types"],
            workflow_stages=stages,
            subtask_templates=templates,
            pointer_strategy=PointerStrategy(
                strategy_id=definition.get("pointer_strategy_id", f"{agent_name}_pointer_strategy"),
                target_types=definition["pointer_target_types"],
                default_edit_policy=definition["edit_policy"],
                description=definition["pointer_description"],
            ),
            memory_strategy=MemoryStrategy(
                memory_keys=definition["memory_keys"],
                retention_policy=definition["retention_policy"],
                description=definition["memory_description"],
            ),
            validation_methods=definition["validation_methods"],
            risk_profile=definition["risk_profile"],
            model_routing=self._model_routing(
                definition["preferred_model_profiles"],
                definition.get("fallback_model_profiles"),
            ),
            notes=definition.get("notes", []),
        )

    def _default_strategy(self) -> AgentStrategy:
        return AgentStrategy(
            agent_name="default_agent",
            description="Generic fallback strategy for agents without a specialized strategy.",
            supported_task_types=["analysis", "planning", "report"],
            workflow_stages=[
                self._stage("understand", "Understand request", "Clarify the objective.", "summary"),
                self._stage("plan", "Plan work", "Create a simple plan.", "plan"),
                self._stage("report", "Report result", "Summarize outcome.", "report"),
            ],
            subtask_templates=[
                self._template(
                    "understand_request",
                    "subtask",
                    "Understand request",
                    "Identify objective, constraints, and output.",
                    "default_agent",
                    10,
                    output_type="summary",
                ),
                self._template(
                    "create_report",
                    "subtask",
                    "Create report",
                    "Summarize the work and next step.",
                    "report_agent",
                    20,
                    depends_on=["understand_request"],
                    output_type="report",
                ),
            ],
            pointer_strategy=PointerStrategy(
                strategy_id="generic_pointer_strategy",
                target_types=["file", "documentation", "unknown"],
                default_edit_policy="targeted_edit_only",
                description="Generic pointer strategy.",
            ),
            memory_strategy=MemoryStrategy(
                memory_keys=["goal", "constraints", "result"],
                retention_policy="workflow_scoped",
                description="Generic workflow-scoped memory.",
            ),
            validation_methods=["manual_review"],
            risk_profile="low",
            model_routing=self._model_routing(["balanced_coder_current"]),
        )

    def _agent_definitions(self) -> dict[str, dict[str, Any]]:
        return {
            "orchestrator_agent": {
                "description": "Coordinates multi-agent workflows, handoffs, checkpoints, and continuation.",
                "supported_task_types": ["workflow_coordination", "handoff", "checkpoint", "continuation"],
                "risk_profile": "medium",
                "preferred_model_profiles": ["planner_future", "balanced_coder_current"],
                "pointer_target_types": ["documentation", "region", "file", "unknown"],
                "edit_policy": "coordination_only_no_direct_edit",
                "pointer_description": "Tracks workflow sections, handoff records, and coordination reports.",
                "memory_keys": ["workflow_id", "phase", "handoffs", "checkpoints", "blockers"],
                "retention_policy": "workflow_scoped",
                "memory_description": "Stores workflow phase and handoff state.",
                "validation_methods": ["workflow_consistency_check", "manual_review"],
                "stages": [
                    ("intake", "Intake workflow", "Understand user goal and active context.", "workflow_intake"),
                    ("route", "Route agents", "Select relevant agents and handoff order.", "agent_route"),
                    ("checkpoint", "Checkpoint", "Create continuation and validation checkpoints.", "checkpoint"),
                    ("report", "Report workflow", "Summarize workflow state.", "report"),
                ],
                "templates": [
                    {"id": "intake_workflow", "title": "Intake workflow", "description": "Capture goal, project path, constraints, and current state.", "priority": 10, "output_type": "workflow_intake"},
                    {"id": "route_agents", "title": "Route agents", "description": "Plan agent order, handoffs, and expected outputs.", "priority": 20, "depends_on": ["intake_workflow"], "output_type": "agent_route"},
                    {"id": "create_checkpoint", "title": "Create checkpoint", "description": "Define validation and continuation checkpoint.", "priority": 30, "depends_on": ["route_agents"], "output_type": "checkpoint"},
                    {"id": "workflow_report", "title": "Workflow report", "description": "Summarize current workflow state and next step.", "assigned_agent": "report_agent", "priority": 40, "depends_on": ["create_checkpoint"], "output_type": "report"},
                ],
            },
            "task_manager_agent": {
                "description": "Manages high-level tasks, phases, statuses, and agent handoffs.",
                "supported_task_types": ["task_intake", "task_status", "coordination", "handoff"],
                "risk_profile": "medium",
                "preferred_model_profiles": ["planner_future", "balanced_coder_current"],
                "pointer_target_types": ["documentation", "region", "unknown"],
                "edit_policy": "task_tracking_only",
                "pointer_description": "Tracks task records and task state sections.",
                "memory_keys": ["task_id", "task_status", "phase", "assigned_agents", "blockers"],
                "retention_policy": "workflow_scoped",
                "memory_description": "Stores task state and decisions.",
                "validation_methods": ["task_consistency_check", "manual_review"],
                "stages": [
                    ("receive", "Receive task", "Receive and classify user task.", "task_record"),
                    ("assign", "Assign agents", "Assign appropriate agents.", "agent_assignment"),
                    ("track", "Track progress", "Track phase and status.", "task_status"),
                    ("close", "Close task", "Record final result.", "task_summary"),
                ],
                "templates": [
                    {"id": "classify_task", "title": "Classify task", "description": "Classify task type, risk, and needed agents.", "priority": 10, "output_type": "classification"},
                    {"id": "assign_agent_work", "title": "Assign agent work", "description": "Define agent handoffs and expected outputs.", "priority": 20, "depends_on": ["classify_task"], "output_type": "handoff_plan"},
                    {"id": "define_checkpoints", "title": "Define checkpoints", "description": "Define validation and reporting checkpoints.", "priority": 30, "depends_on": ["assign_agent_work"], "output_type": "checkpoint_plan"},
                ],
            },
            "task_planner_agent": {
                "description": "Creates structured plans, dependencies, phases, and validation checkpoints.",
                "supported_task_types": ["planning", "task_breakdown", "dependency_mapping"],
                "risk_profile": "low",
                "preferred_model_profiles": ["planner_future", "balanced_coder_current"],
                "pointer_target_types": ["documentation", "region", "unknown"],
                "edit_policy": "planning_only",
                "pointer_description": "Tracks plan sections and dependency records.",
                "memory_keys": ["plan", "dependencies", "assumptions", "validation"],
                "retention_policy": "workflow_scoped",
                "memory_description": "Stores plans and dependency assumptions.",
                "validation_methods": ["plan_consistency_check", "manual_review"],
                "stages": [
                    ("analyze", "Analyze goal", "Understand goal and constraints.", "analysis"),
                    ("breakdown", "Break down task", "Split work into phases.", "task_breakdown"),
                    ("dependency_map", "Map dependencies", "Identify dependencies and blockers.", "dependency_map"),
                    ("validation_plan", "Plan validation", "Define validation checks.", "validation_plan"),
                ],
                "templates": [
                    {"id": "analyze_goal", "title": "Analyze goal", "description": "Identify objective, constraints, and deliverables.", "priority": 10, "output_type": "analysis"},
                    {"id": "create_breakdown", "title": "Create breakdown", "description": "Create phased task breakdown.", "priority": 20, "depends_on": ["analyze_goal"], "output_type": "task_breakdown"},
                    {"id": "map_dependencies", "title": "Map dependencies", "description": "Map dependencies, blockers, and validation points.", "priority": 30, "depends_on": ["create_breakdown"], "output_type": "dependency_map"},
                ],
            },
            "developer_agent": {
                "description": "Plans coding, debugging, refactoring, integration, and validation work.",
                "supported_task_types": ["coding", "debugging", "refactor", "integration", "test", "documentation"],
                "risk_profile": "medium",
                "preferred_model_profiles": ["deep_coder_future", "balanced_coder_current"],
                "pointer_target_types": ["file", "function", "class", "method", "test", "config", "documentation"],
                "edit_policy": "targeted_edit_only",
                "pointer_description": "Tracks files, functions, classes, tests, and config targets.",
                "memory_keys": ["requirements", "file_map", "patch_plan", "test_commands", "reports"],
                "retention_policy": "project_and_workflow_scoped",
                "memory_description": "Stores code decisions and validation history.",
                "validation_methods": ["py_compile", "unit_tests", "lint", "smoke_test", "manual_review"],
                "stages": [
                    ("analyze_requirements", "Analyze requirements", "Understand requested code change.", "analysis"),
                    ("map_code", "Map code", "Find relevant files, classes, and functions.", "code_map"),
                    ("design_patch", "Design patch", "Plan precise changes.", "patch_plan"),
                    ("validate", "Validate", "Plan tests and checks.", "validation_plan"),
                    ("report", "Report", "Record planned code work.", "report"),
                ],
                "templates": [
                    {"id": "analyze_requirements", "title": "Analyze requirements", "description": "Identify coding objective and constraints.", "priority": 10, "output_type": "analysis"},
                    {"id": "map_code_targets", "title": "Map code targets", "description": "Identify files, functions, classes, and tests likely affected.", "priority": 20, "depends_on": ["analyze_requirements"], "output_type": "code_map", "pointer_strategy": "python_ast_or_file_region"},
                    {"id": "design_patch", "title": "Design patch", "description": "Create precise patch plan before editing.", "priority": 30, "depends_on": ["map_code_targets"], "output_type": "patch_plan"},
                    {"id": "validate_change", "task_type": "validation", "title": "Validate change", "description": "Define compile, test, lint, or smoke checks.", "priority": 40, "depends_on": ["design_patch"], "output_type": "validation_plan", "validation_method": "compile_test_lint"},
                    {"id": "create_development_report", "title": "Create development report", "description": "Summarize implementation plan, files, tests, and risks.", "assigned_agent": "report_agent", "priority": 50, "depends_on": ["validate_change"], "output_type": "report"},
                ],
            },
            "filesystem_agent": {
                "description": "Plans safe file reads/writes, file targeting, diffs, and filesystem boundaries.",
                "supported_task_types": ["file_read", "file_write_plan", "file_diff", "file_validation"],
                "risk_profile": "medium",
                "preferred_model_profiles": ["fast_coder_current", "balanced_coder_current"],
                "pointer_target_types": ["file", "region", "config", "documentation"],
                "edit_policy": "scoped_file_target_only",
                "pointer_description": "Tracks exact file paths and safe file regions.",
                "memory_keys": ["file_path", "operation", "diff_summary", "validation"],
                "retention_policy": "workflow_scoped",
                "memory_description": "Stores file operation plans and boundaries.",
                "validation_methods": ["path_scope_check", "diff_check", "manual_review"],
                "stages": [
                    ("identify_path", "Identify path", "Identify file target and scope.", "file_target"),
                    ("check_scope", "Check scope", "Validate path rules.", "policy_decision"),
                    ("plan_change", "Plan change", "Plan file read/write/diff.", "file_plan"),
                    ("report", "Report", "Summarize filesystem action.", "report"),
                ],
                "templates": [
                    {"id": "identify_file_target", "title": "Identify file target", "description": "Identify file path and purpose.", "priority": 10, "output_type": "file_target"},
                    {"id": "check_file_scope", "task_type": "validation", "title": "Check file scope", "description": "Check file path against scope policy.", "assigned_agent": "policy_agent", "priority": 20, "depends_on": ["identify_file_target"], "output_type": "policy_decision", "validation_method": "path_scope_check"},
                    {"id": "plan_file_operation", "title": "Plan file operation", "description": "Plan read/write/diff action without executing yet.", "priority": 30, "depends_on": ["check_file_scope"], "output_type": "file_plan"},
                ],
            },
            "terminal_agent": {
                "description": "Plans safe command execution, policy checks, and output capture.",
                "supported_task_types": ["command_plan", "safe_execution", "output_analysis"],
                "risk_profile": "medium",
                "preferred_model_profiles": ["fast_coder_current", "balanced_coder_current"],
                "pointer_target_types": ["file", "region", "unknown"],
                "edit_policy": "no_edit_without_filesystem_agent",
                "pointer_description": "Tracks command target paths and output records.",
                "memory_keys": ["command_intent", "working_directory", "stdout", "stderr", "return_code"],
                "retention_policy": "workflow_scoped",
                "memory_description": "Stores commands and outputs.",
                "validation_methods": ["policy_check", "return_code_check", "manual_review"],
                "stages": [
                    ("parse_command", "Parse command", "Understand command purpose.", "intent"),
                    ("check_policy", "Check policy", "Validate command and path.", "policy_decision"),
                    ("capture_output", "Capture output", "Record stdout/stderr later.", "command_result"),
                    ("summarize", "Summarize", "Summarize command result.", "summary"),
                ],
                "templates": [
                    {"id": "parse_command_intent", "title": "Parse command intent", "description": "Explain command purpose and risk.", "priority": 10, "output_type": "intent"},
                    {"id": "check_command_policy", "task_type": "validation", "title": "Check command policy", "description": "Verify command and path before execution.", "assigned_agent": "policy_agent", "priority": 20, "depends_on": ["parse_command_intent"], "output_type": "policy_decision", "validation_method": "policy_check"},
                    {"id": "summarize_terminal_result", "title": "Summarize terminal result", "description": "Summarize output and next action.", "priority": 30, "depends_on": ["check_command_policy"], "output_type": "summary"},
                ],
            },
            "git_agent": {
                "description": "Plans Git status, diffs, commits, branches, and checkpoints.",
                "supported_task_types": ["git_status", "git_diff", "git_commit", "checkpoint"],
                "risk_profile": "medium",
                "preferred_model_profiles": ["fast_coder_current", "balanced_coder_current"],
                "pointer_target_types": ["file", "documentation", "region"],
                "edit_policy": "git_metadata_and_checkpoint_only",
                "pointer_description": "Tracks changed files and checkpoint reports.",
                "memory_keys": ["branch", "status", "diff", "commit_id", "commit_message"],
                "retention_policy": "project_scoped",
                "memory_description": "Stores Git checkpoint history.",
                "validation_methods": ["git_status_check", "diff_review", "manual_review"],
                "stages": [
                    ("status", "Check status", "Inspect current Git state.", "git_status"),
                    ("diff", "Review diff", "Review staged/unstaged changes.", "git_diff"),
                    ("checkpoint", "Checkpoint", "Plan or create checkpoint later.", "checkpoint"),
                ],
                "templates": [
                    {"id": "check_git_status", "title": "Check Git status", "description": "Inspect current branch and status.", "priority": 10, "output_type": "git_status"},
                    {"id": "review_git_diff", "title": "Review Git diff", "description": "Review changed files and summarize.", "priority": 20, "depends_on": ["check_git_status"], "output_type": "diff_summary"},
                    {"id": "prepare_checkpoint", "title": "Prepare checkpoint", "description": "Prepare checkpoint message and files.", "priority": 30, "depends_on": ["review_git_diff"], "output_type": "checkpoint_plan"},
                ],
            },
            "memory_agent": {
                "description": "Manages memory records, decisions, actions, and continuation context.",
                "supported_task_types": ["memory_write", "memory_read", "decision_record", "continuation"],
                "risk_profile": "low",
                "preferred_model_profiles": ["fast_coder_current", "balanced_coder_current"],
                "pointer_target_types": ["documentation", "region", "unknown"],
                "edit_policy": "memory_record_only",
                "pointer_description": "Tracks memory records and continuation references.",
                "memory_keys": ["task_id", "decision", "action", "artifact", "continuation"],
                "retention_policy": "project_and_workflow_scoped",
                "memory_description": "Stores durable decisions and continuation state.",
                "validation_methods": ["memory_consistency_check", "manual_review"],
                "stages": [
                    ("read_context", "Read context", "Load relevant memory.", "memory_context"),
                    ("write_record", "Write record", "Plan memory update.", "memory_record"),
                    ("index", "Index", "Index artifacts for continuation.", "memory_index"),
                ],
                "templates": [
                    {"id": "load_memory_context", "title": "Load memory context", "description": "Identify useful prior decisions and records.", "priority": 10, "output_type": "memory_context"},
                    {"id": "plan_memory_update", "title": "Plan memory update", "description": "Prepare action/decision memory update.", "priority": 20, "depends_on": ["load_memory_context"], "output_type": "memory_record"},
                    {"id": "index_continuation", "title": "Index continuation", "description": "Prepare continuation pointers and artifact paths.", "priority": 30, "depends_on": ["plan_memory_update"], "output_type": "memory_index"},
                ],
            },
            "mcp_agent": {
                "description": "Plans MCP server/tool integration under policy control.",
                "supported_task_types": ["mcp_tool_map", "mcp_policy_check", "mcp_handoff"],
                "risk_profile": "medium",
                "preferred_model_profiles": ["balanced_coder_current", "fast_coder_current"],
                "pointer_target_types": ["config", "file", "documentation", "region"],
                "edit_policy": "policy_checked_mcp_config_only",
                "pointer_description": "Tracks MCP server config, tool mappings, and policy controls.",
                "memory_keys": ["server", "tool", "policy", "handoff", "audit"],
                "retention_policy": "project_scoped",
                "memory_description": "Stores MCP integration plans and policy mapping.",
                "validation_methods": ["policy_check", "config_check", "manual_review"],
                "stages": [
                    ("map_tools", "Map tools", "Identify MCP tools and purposes.", "tool_map"),
                    ("check_policy", "Check policy", "Ensure tool calls pass policy.", "policy_map"),
                    ("handoff", "Handoff", "Define agent-tool handoff.", "handoff"),
                ],
                "templates": [
                    {"id": "map_mcp_tools", "title": "Map MCP tools", "description": "Map MCP servers, tools, and capabilities.", "priority": 10, "output_type": "tool_map"},
                    {"id": "check_mcp_policy", "task_type": "validation", "title": "Check MCP policy", "description": "Define policy checks for MCP tool use.", "assigned_agent": "policy_agent", "priority": 20, "depends_on": ["map_mcp_tools"], "output_type": "policy_map", "validation_method": "policy_check"},
                    {"id": "define_mcp_handoff", "title": "Define MCP handoff", "description": "Define safe handoff format for MCP tools.", "priority": 30, "depends_on": ["check_mcp_policy"], "output_type": "handoff"},
                ],
            },
            "policy_agent": {
                "description": "Evaluates paths, commands, scope, risk, and approval requirements.",
                "supported_task_types": ["policy_check", "scope_check", "risk_classification", "approval_requirement"],
                "risk_profile": "high",
                "preferred_model_profiles": ["balanced_coder_current", "fast_coder_current"],
                "pointer_target_types": ["config", "documentation", "region", "unknown"],
                "edit_policy": "policy_rules_only",
                "pointer_description": "Tracks policy rules, decisions, and risk records.",
                "memory_keys": ["scope", "risk", "decision", "matched_rule", "approval_required"],
                "retention_policy": "workflow_scoped",
                "memory_description": "Stores policy decisions and matched rules.",
                "validation_methods": ["scope_check", "risk_check", "manual_review"],
                "stages": [
                    ("identify_action", "Identify action", "Identify proposed action and target.", "action_record"),
                    ("check_rules", "Check rules", "Evaluate policy and scope.", "policy_decision"),
                    ("record_decision", "Record decision", "Record allow/block/approval decision.", "decision_record"),
                ],
                "templates": [
                    {"id": "identify_policy_target", "title": "Identify policy target", "description": "Identify path, command, URL, or action to evaluate.", "priority": 10, "output_type": "action_record"},
                    {"id": "evaluate_policy_rules", "task_type": "validation", "title": "Evaluate policy rules", "description": "Evaluate scope and risk rules.", "priority": 20, "depends_on": ["identify_policy_target"], "output_type": "policy_decision", "validation_method": "policy_check"},
                    {"id": "record_policy_decision", "title": "Record policy decision", "description": "Record allow/block/approval-needed result.", "priority": 30, "depends_on": ["evaluate_policy_rules"], "output_type": "decision_record"},
                ],
            },
            "approval_agent": {
                "description": "Manages approval gates and records user decisions.",
                "supported_task_types": ["approval_gate", "approval_record", "risk_acceptance"],
                "risk_profile": "high",
                "preferred_model_profiles": ["balanced_coder_current", "fast_coder_current"],
                "pointer_target_types": ["documentation", "region", "unknown"],
                "edit_policy": "approval_records_only",
                "pointer_description": "Tracks approval records and high-risk decision points.",
                "memory_keys": ["approval_id", "request", "decision", "risk", "timestamp"],
                "retention_policy": "workflow_scoped",
                "memory_description": "Stores approval decisions and risk notes.",
                "validation_methods": ["manual_approval", "risk_review"],
                "stages": [
                    ("prepare_request", "Prepare approval request", "Prepare user approval prompt.", "approval_request"),
                    ("record_decision", "Record decision", "Record user decision.", "approval_record"),
                    ("enforce", "Enforce", "Apply decision to workflow state.", "approval_state"),
                ],
                "templates": [
                    {"id": "prepare_approval_request", "title": "Prepare approval request", "description": "Prepare approval request with risks and expected action.", "priority": 10, "output_type": "approval_request"},
                    {"id": "record_approval_decision", "title": "Record approval decision", "description": "Record approval or rejection.", "priority": 20, "depends_on": ["prepare_approval_request"], "output_type": "approval_record"},
                    {"id": "apply_approval_state", "title": "Apply approval state", "description": "Mark workflow as approved, blocked, or pending.", "priority": 30, "depends_on": ["record_approval_decision"], "output_type": "approval_state"},
                ],
            },
            "browser_driver_agent": {
                "description": "Plans browser session state, navigation, page observation, and allowed interaction.",
                "supported_task_types": ["browser_navigation", "page_observation", "form_flow", "workflow_logging"],
                "risk_profile": "medium",
                "preferred_model_profiles": ["balanced_coder_current", "fast_coder_current"],
                "pointer_target_types": ["file", "function", "region", "documentation", "unknown"],
                "edit_policy": "scoped_browser_workflow_only",
                "pointer_description": "Tracks browser workflow code, selectors, page-state sections, and reports.",
                "memory_keys": ["target_scope", "page_state", "selectors", "actions", "result"],
                "retention_policy": "workflow_scoped",
                "memory_description": "Stores page state and browser flow context.",
                "validation_methods": ["scope_check", "dry_run_plan", "manual_review"],
                "stages": [
                    ("define_goal", "Define browser goal", "Clarify target and allowed scope.", "browser_goal"),
                    ("map_state", "Map page state", "Plan page state observation.", "page_state_plan"),
                    ("plan_interaction", "Plan interaction", "Plan allowed interactions.", "interaction_plan"),
                    ("report", "Report", "Summarize browser workflow.", "browser_report"),
                ],
                "templates": [
                    {"id": "define_browser_goal", "title": "Define browser goal", "description": "Clarify target site, scope, and expected result.", "priority": 10, "output_type": "browser_goal"},
                    {"id": "map_page_state", "title": "Map page state", "description": "Plan how to observe DOM/page state.", "priority": 20, "depends_on": ["define_browser_goal"], "output_type": "page_state_plan", "pointer_strategy": "browser_page_region"},
                    {"id": "plan_allowed_interaction", "title": "Plan allowed interaction", "description": "Plan allowed clicks, forms, waits, and captures.", "priority": 30, "depends_on": ["map_page_state"], "output_type": "interaction_plan"},
                    {"id": "create_browser_report", "title": "Create browser report", "description": "Summarize browser workflow and outputs.", "assigned_agent": "report_agent", "priority": 40, "depends_on": ["plan_allowed_interaction"], "output_type": "browser_report"},
                ],
            },
            "automation_agent": {
                "description": "Plans repeatable workflow automation, scheduling, triggers, and result capture.",
                "supported_task_types": ["workflow_automation", "trigger_plan", "retry_plan", "result_capture"],
                "risk_profile": "medium",
                "preferred_model_profiles": ["balanced_coder_current", "fast_coder_current"],
                "pointer_target_types": ["file", "function", "region", "config", "documentation"],
                "edit_policy": "scoped_automation_workflow_only",
                "pointer_description": "Tracks automation workflows, triggers, retry handlers, and report code.",
                "memory_keys": ["workflow", "trigger", "inputs", "outputs", "retry_rules", "result"],
                "retention_policy": "project_and_workflow_scoped",
                "memory_description": "Stores automation workflow structure.",
                "validation_methods": ["dry_run_plan", "policy_check", "manual_review"],
                "stages": [
                    ("define_workflow", "Define workflow", "Clarify automation purpose and boundaries.", "workflow_goal"),
                    ("map_steps", "Map steps", "Break workflow into actions and checks.", "step_map"),
                    ("plan_resilience", "Plan resilience", "Plan retries, errors, and logging.", "resilience_plan"),
                    ("report", "Report", "Summarize automation plan.", "report"),
                ],
                "templates": [
                    {"id": "define_automation_workflow", "title": "Define automation workflow", "description": "Clarify automation trigger, inputs, boundaries, and output.", "priority": 10, "output_type": "workflow_goal"},
                    {"id": "map_automation_steps", "title": "Map automation steps", "description": "Break automation into ordered actions and checks.", "priority": 20, "depends_on": ["define_automation_workflow"], "output_type": "step_map"},
                    {"id": "plan_error_handling", "title": "Plan error handling", "description": "Plan retries, alternatives, and reporting.", "priority": 30, "depends_on": ["map_automation_steps"], "output_type": "resilience_plan"},
                    {"id": "create_automation_report", "title": "Create automation report", "description": "Summarize automation workflow and validation plan.", "assigned_agent": "report_agent", "priority": 40, "depends_on": ["plan_error_handling"], "output_type": "report"},
                ],
            },
            "discovery_agent": {
                "description": "Plans authorized discovery of project structure, files, routes, configs, and integration points.",
                "supported_task_types": ["project_discovery", "file_mapping", "route_mapping", "config_mapping"],
                "risk_profile": "low",
                "preferred_model_profiles": ["balanced_coder_current", "fast_coder_current"],
                "pointer_target_types": ["file", "config", "documentation", "region", "unknown"],
                "edit_policy": "read_only_mapping",
                "pointer_description": "Tracks discovered files, config sections, routes, and report sections.",
                "memory_keys": ["files", "routes", "configs", "frameworks", "entrypoints"],
                "retention_policy": "project_scoped",
                "memory_description": "Stores project map and discovery results.",
                "validation_methods": ["path_scope_check", "manual_review"],
                "stages": [
                    ("scope", "Confirm scope", "Confirm discovery boundaries.", "scope"),
                    ("map_files", "Map files", "Identify relevant files and directories.", "file_map"),
                    ("map_configs", "Map configs", "Identify configs and entrypoints.", "config_map"),
                    ("summarize", "Summarize", "Summarize discovery result.", "report"),
                ],
                "templates": [
                    {"id": "confirm_discovery_scope", "title": "Confirm discovery scope", "description": "Confirm allowed project scope.", "priority": 10, "output_type": "scope"},
                    {"id": "map_project_files", "title": "Map project files", "description": "Identify relevant files, folders, and entrypoints.", "priority": 20, "depends_on": ["confirm_discovery_scope"], "output_type": "file_map"},
                    {"id": "map_project_configs", "title": "Map project configs", "description": "Identify config files and integration points.", "priority": 30, "depends_on": ["map_project_files"], "output_type": "config_map"},
                    {"id": "create_discovery_report", "title": "Create discovery report", "description": "Summarize discovery result and continuation notes.", "assigned_agent": "report_agent", "priority": 40, "depends_on": ["map_project_configs"], "output_type": "report"},
                ],
            },
            "security_agent": {
                "description": "Plans authorized security review, safe checks, evidence collection, and remediation.",
                "supported_task_types": ["authorized_security_review", "scope_validation", "control_check", "remediation_report"],
                "risk_profile": "high",
                "preferred_model_profiles": ["security_reasoner_future", "balanced_coder_current"],
                "pointer_target_types": ["config", "documentation", "region", "file", "unknown"],
                "edit_policy": "evidence_and_remediation_only",
                "pointer_description": "Tracks scope, controls, evidence, config, and remediation sections.",
                "memory_keys": ["scope", "constraints", "controls", "evidence", "risk_summary", "remediation"],
                "retention_policy": "workflow_scoped_with_safety_boundaries",
                "memory_description": "Stores scope and defensive security evidence.",
                "validation_methods": ["scope_check", "policy_check", "manual_review", "defensive_validation"],
                "notes": ["Defensive validation only.", "No reusable bypass/evasion tooling.", "No stealth tooling."],
                "stages": [
                    ("confirm_scope", "Confirm scope", "Confirm allowed assets and boundaries.", "scope_record"),
                    ("map_controls", "Map controls", "Identify relevant controls and safe checks.", "control_map"),
                    ("collect_evidence", "Collect evidence", "Plan non-destructive evidence collection.", "evidence_plan"),
                    ("remediate", "Plan remediation", "Create defensive remediation guidance.", "remediation_report"),
                ],
                "templates": [
                    {"id": "confirm_authorized_scope", "title": "Confirm authorized scope", "description": "Record scope, allowed targets, and constraints.", "priority": 10, "output_type": "scope_record", "validation_method": "scope_check"},
                    {"id": "map_security_controls", "title": "Map security controls", "description": "Identify controls, assumptions, and safe validation points.", "priority": 20, "depends_on": ["confirm_authorized_scope"], "output_type": "control_map"},
                    {"id": "plan_safe_checks", "title": "Plan safe checks", "description": "Plan non-destructive defensive checks only.", "priority": 30, "depends_on": ["map_security_controls"], "output_type": "safe_check_plan"},
                    {"id": "prepare_remediation_report", "title": "Prepare remediation report", "description": "Summarize evidence and defensive fixes.", "assigned_agent": "report_agent", "priority": 40, "depends_on": ["plan_safe_checks"], "output_type": "remediation_report"},
                ],
            },
            "vulnerability_agent": {
                "description": "Plans authorized vulnerability validation, severity analysis, evidence, and remediation.",
                "supported_task_types": ["vulnerability_validation", "severity_analysis", "evidence_mapping", "remediation"],
                "risk_profile": "high",
                "preferred_model_profiles": ["security_reasoner_future", "balanced_coder_current"],
                "pointer_target_types": ["config", "file", "documentation", "region", "unknown"],
                "edit_policy": "authorized_validation_and_remediation_only",
                "pointer_description": "Tracks vulnerability evidence, affected components, and remediation targets.",
                "memory_keys": ["scope", "finding", "evidence", "severity", "affected_component", "remediation"],
                "retention_policy": "workflow_scoped_with_safety_boundaries",
                "memory_description": "Stores vulnerability evidence and remediation decisions.",
                "validation_methods": ["scope_check", "evidence_check", "remediation_review", "manual_review"],
                "notes": ["Authorized scope required.", "No weaponization.", "Focus on remediation and safe validation."],
                "stages": [
                    ("confirm_scope", "Confirm scope", "Confirm authorized target and boundaries.", "scope_record"),
                    ("classify_finding", "Classify finding", "Classify suspected issue safely.", "finding_classification"),
                    ("map_evidence", "Map evidence", "Plan evidence collection without harmful execution.", "evidence_plan"),
                    ("remediate", "Plan remediation", "Create remediation and validation plan.", "remediation_plan"),
                ],
                "templates": [
                    {"id": "confirm_vulnerability_scope", "title": "Confirm vulnerability scope", "description": "Record authorization and target boundaries.", "priority": 10, "output_type": "scope_record", "validation_method": "scope_check"},
                    {"id": "classify_vulnerability_candidate", "title": "Classify vulnerability candidate", "description": "Classify suspected issue and affected component.", "priority": 20, "depends_on": ["confirm_vulnerability_scope"], "output_type": "finding_classification"},
                    {"id": "map_safe_evidence", "title": "Map safe evidence", "description": "Plan safe evidence collection and severity reasoning.", "priority": 30, "depends_on": ["classify_vulnerability_candidate"], "output_type": "evidence_plan"},
                    {"id": "write_remediation_plan", "title": "Write remediation plan", "description": "Write defensive remediation and verification plan.", "assigned_agent": "report_agent", "priority": 40, "depends_on": ["map_safe_evidence"], "output_type": "remediation_plan"},
                ],
            },
            "anti_bot_agent": {
                "description": "Plans defensive anti-bot system analysis and validation of protected workflows.",
                "supported_task_types": ["anti_bot_review", "protected_workflow_mapping", "defensive_validation_plan"],
                "risk_profile": "high",
                "preferred_model_profiles": ["security_reasoner_future", "balanced_coder_current"],
                "pointer_target_types": ["config", "documentation", "region", "file", "unknown"],
                "edit_policy": "defensive_analysis_only",
                "pointer_description": "Tracks protected workflows, backend checks, logs, and defensive report sections.",
                "memory_keys": ["scope", "protected_workflow", "signals", "backend_checks", "observations", "recommendations"],
                "retention_policy": "workflow_scoped_with_safety_boundaries",
                "memory_description": "Stores defensive anti-bot observations and recommendations.",
                "validation_methods": ["scope_check", "backend_validation_review", "manual_review"],
                "notes": ["No CAPTCHA solving.", "No stealth browser evasion.", "No proxy evasion.", "Defensive analysis only."],
                "stages": [
                    ("confirm_scope", "Confirm scope", "Confirm allowed protected workflow.", "scope_record"),
                    ("map_workflow", "Map protected workflow", "Map where validation happens.", "workflow_map"),
                    ("review_controls", "Review controls", "Review backend validation and logging assumptions.", "control_review"),
                    ("report", "Report", "Write defensive recommendations.", "defensive_report"),
                ],
                "templates": [
                    {"id": "confirm_antibot_scope", "title": "Confirm anti-bot scope", "description": "Confirm allowed workflow and constraints.", "priority": 10, "output_type": "scope_record", "validation_method": "scope_check"},
                    {"id": "map_protected_workflow", "title": "Map protected workflow", "description": "Map forms, tokens, sessions, and backend validation points at a high level.", "priority": 20, "depends_on": ["confirm_antibot_scope"], "output_type": "workflow_map"},
                    {"id": "review_backend_validation", "title": "Review backend validation", "description": "Plan defensive review of server-side validation and logging.", "priority": 30, "depends_on": ["map_protected_workflow"], "output_type": "control_review"},
                    {"id": "create_antibot_report", "title": "Create anti-bot report", "description": "Summarize defensive findings and improvements.", "assigned_agent": "report_agent", "priority": 40, "depends_on": ["review_backend_validation"], "output_type": "defensive_report"},
                ],
            },
            "anti_bot_resilience_agent": {
                "description": "Plans defensive resilience checks for anti-bot validation, backend tokens, sessions, and rate limits.",
                "supported_task_types": ["resilience_review", "token_lifecycle_review", "rate_limit_observation", "backend_validation_review"],
                "risk_profile": "high",
                "preferred_model_profiles": ["security_reasoner_future", "balanced_coder_current"],
                "pointer_target_types": ["config", "documentation", "region", "file", "unknown"],
                "edit_policy": "defensive_resilience_only",
                "pointer_description": "Tracks token lifecycle, session validation, rate-limit config, logs, and reports.",
                "memory_keys": ["scope", "token_lifecycle", "session_rules", "rate_limits", "logs", "recommendations"],
                "retention_policy": "workflow_scoped_with_safety_boundaries",
                "memory_description": "Stores anti-bot resilience review context.",
                "validation_methods": ["scope_check", "backend_validation_review", "rate_limit_observation", "manual_review"],
                "notes": ["No bypass automation.", "No CAPTCHA solving.", "No stealth tooling.", "Backend defensive validation only."],
                "stages": [
                    ("confirm_scope", "Confirm scope", "Confirm allowed resilience review boundaries.", "scope_record"),
                    ("map_tokens", "Map token lifecycle", "Map token creation, expiry, reuse, and validation.", "token_map"),
                    ("map_sessions", "Map session checks", "Review session/cookie/CSRF validation.", "session_map"),
                    ("map_rate_limits", "Map rate limits", "Review rate-limit observation points.", "rate_limit_map"),
                    ("report", "Report", "Write resilience improvement report.", "resilience_report"),
                ],
                "templates": [
                    {"id": "confirm_resilience_scope", "title": "Confirm resilience scope", "description": "Confirm allowed target, workflow, and boundaries.", "priority": 10, "output_type": "scope_record", "validation_method": "scope_check"},
                    {"id": "map_token_lifecycle", "title": "Map token lifecycle", "description": "Plan review of token issue, expiry, reuse, and server validation.", "priority": 20, "depends_on": ["confirm_resilience_scope"], "output_type": "token_map"},
                    {"id": "map_session_validation", "title": "Map session validation", "description": "Plan review of session, cookie, CSRF, and direct API validation.", "priority": 30, "depends_on": ["map_token_lifecycle"], "output_type": "session_map"},
                    {"id": "map_rate_limit_observation", "title": "Map rate-limit observation", "description": "Plan safe observation of rate-limit and logging behavior.", "priority": 40, "depends_on": ["map_session_validation"], "output_type": "rate_limit_map"},
                    {"id": "create_resilience_report", "title": "Create resilience report", "description": "Summarize defensive improvements and validation plan.", "assigned_agent": "report_agent", "priority": 50, "depends_on": ["map_rate_limit_observation"], "output_type": "resilience_report"},
                ],
            },
            "research_agent": {
                "description": "Plans research, source gathering, evidence comparison, and citation-ready summaries.",
                "supported_task_types": ["research", "source_review", "comparison", "summary"],
                "risk_profile": "low",
                "preferred_model_profiles": ["external_api_future", "balanced_coder_current"],
                "pointer_target_types": ["documentation", "region", "unknown"],
                "edit_policy": "citation_grounded_summary_only",
                "pointer_description": "Tracks source notes, evidence sections, and report sections.",
                "memory_keys": ["question", "sources", "evidence", "uncertainty", "summary"],
                "retention_policy": "workflow_scoped",
                "memory_description": "Stores source and evidence summaries.",
                "validation_methods": ["source_check", "citation_check", "manual_review"],
                "stages": [
                    ("question", "Define question", "Clarify research question.", "question"),
                    ("sources", "Gather sources", "Find relevant sources.", "source_list"),
                    ("compare", "Compare evidence", "Compare facts and uncertainty.", "evidence_summary"),
                    ("summary", "Write summary", "Create grounded summary.", "research_report"),
                ],
                "templates": [
                    {"id": "define_research_question", "title": "Define research question", "description": "Clarify scope and needed evidence.", "priority": 10, "output_type": "question"},
                    {"id": "collect_sources", "title": "Collect sources", "description": "Identify trustworthy sources.", "priority": 20, "depends_on": ["define_research_question"], "output_type": "source_list"},
                    {"id": "compare_evidence", "title": "Compare evidence", "description": "Compare findings and uncertainty.", "priority": 30, "depends_on": ["collect_sources"], "output_type": "evidence_summary"},
                    {"id": "write_research_report", "title": "Write research report", "description": "Create citation-ready summary.", "assigned_agent": "report_agent", "priority": 40, "depends_on": ["compare_evidence"], "output_type": "research_report"},
                ],
            },
            "infrastructure_agent": {
                "description": "Plans deployment, service inspection, health checks, and rollback-safe infrastructure work.",
                "supported_task_types": ["deployment_plan", "service_check", "docker", "vps", "health_check"],
                "risk_profile": "high",
                "preferred_model_profiles": ["balanced_coder_current", "fast_coder_current"],
                "pointer_target_types": ["config", "file", "documentation", "region", "unknown"],
                "edit_policy": "config_targeted_edit_with_rollback",
                "pointer_description": "Tracks config files, service definitions, health checks, and rollback plans.",
                "memory_keys": ["environment", "services", "ports", "configs", "rollback_plan", "health_checks"],
                "retention_policy": "project_and_workflow_scoped",
                "memory_description": "Stores deployment and service context.",
                "validation_methods": ["health_check", "config_check", "rollback_check", "manual_review"],
                "stages": [
                    ("inspect", "Inspect environment", "Understand host, services, and constraints.", "environment_summary"),
                    ("plan", "Plan change", "Plan safe infrastructure update.", "infra_plan"),
                    ("health", "Plan health checks", "Plan health checks and rollback.", "health_plan"),
                    ("report", "Report", "Summarize infrastructure plan.", "report"),
                ],
                "templates": [
                    {"id": "inspect_environment", "title": "Inspect environment", "description": "Identify services, paths, ports, containers, and constraints.", "priority": 10, "output_type": "environment_summary"},
                    {"id": "plan_infrastructure_change", "title": "Plan infrastructure change", "description": "Create safe deployment or config plan.", "priority": 20, "depends_on": ["inspect_environment"], "output_type": "infra_plan"},
                    {"id": "plan_health_checks", "task_type": "validation", "title": "Plan health checks", "description": "Define checks and rollback condition.", "priority": 30, "depends_on": ["plan_infrastructure_change"], "output_type": "health_check_plan", "validation_method": "health_check"},
                    {"id": "create_infrastructure_report", "title": "Create infrastructure report", "description": "Summarize infrastructure plan and risks.", "assigned_agent": "report_agent", "priority": 40, "depends_on": ["plan_health_checks"], "output_type": "report"},
                ],
            },
            "report_agent": {
                "description": "Plans artifact collection, summary writing, report generation, and output indexing.",
                "supported_task_types": ["summary", "report", "index", "audit_trail"],
                "risk_profile": "low",
                "preferred_model_profiles": ["report_writer_future", "balanced_coder_current"],
                "pointer_target_types": ["documentation", "region", "file"],
                "edit_policy": "report_section_only",
                "pointer_description": "Tracks report sections, artifacts, and indexes.",
                "memory_keys": ["artifacts", "summary", "report_paths", "next_steps"],
                "retention_policy": "workflow_scoped",
                "memory_description": "Stores outputs and next steps.",
                "validation_methods": ["manual_review", "artifact_check"],
                "stages": [
                    ("collect", "Collect artifacts", "Collect reports, logs, workflow records, and memory.", "artifact_list"),
                    ("summarize", "Summarize findings", "Create clear summary.", "summary"),
                    ("index", "Index outputs", "Record report paths and next steps.", "index"),
                ],
                "templates": [
                    {"id": "collect_artifacts", "title": "Collect artifacts", "description": "Identify workflow records, reports, logs, and memory items.", "priority": 10, "output_type": "artifact_list"},
                    {"id": "write_summary", "title": "Write summary", "description": "Summarize result, validation, and next step.", "priority": 20, "depends_on": ["collect_artifacts"], "output_type": "summary"},
                    {"id": "index_report_outputs", "title": "Index report outputs", "description": "Record paths and future continuation notes.", "priority": 30, "depends_on": ["write_summary"], "output_type": "report_index"},
                ],
            },
        }


def _demo() -> None:
    registry = AgentStrategyRegistry()
    coverage = registry.coverage_report()

    print("=== AGENT STRATEGY REGISTRY DEMO ===")
    print(f"Required agents: {coverage['required_agent_count']}")
    print(f"Strategy agents: {coverage['strategy_agent_count']}")
    print(f"Coverage OK: {coverage['coverage_ok']}")
    print(f"Missing required agents: {len(coverage['missing_agents'])}")
    print(f"Extra strategies: {len(coverage['extra_agents'])}")

    if coverage["missing_agents"]:
        print("Missing:", ", ".join(coverage["missing_agents"]))

    print()
    print("=== AGENT STRATEGIES ===")
    for agent_name in registry.list_agents():
        if agent_name == "default_agent":
            continue
        summary = registry.summarize_strategy(agent_name)
        print(
            f"- {agent_name}: "
            f"stages={summary['workflow_stage_count']}, "
            f"subtasks={summary['subtask_template_count']}, "
            f"risk={summary['risk_profile']}"
        )

    print()
    print("=== DEVELOPER SUBTASK SUGGESTION DEMO ===")
    subtasks = registry.suggest_subtasks(
        agent_name="developer_agent",
        task="Add task-level model routing.",
        workflow_id="workflow_demo",
        project_path="/workspace/private-ai-agent",
    )

    for subtask in subtasks:
        print(f"- {subtask['plan_key']} -> {subtask['assigned_agent']}")

    path = registry.export_strategy_report("developer_agent")
    print()
    print(f"Developer strategy report: {path}")


if __name__ == "__main__":
    _demo()
