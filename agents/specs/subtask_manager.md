# Subtask Manager

## Purpose

The Subtask Manager creates the first hierarchical task structure for a workflow.

For now, it uses deterministic rules. It does not call an LLM.

## Responsibilities

- Create an initial subtask plan from a task request.
- Use a simple, repeatable planning strategy.
- Convert a subtask plan into a `TaskGraphRecord`.
- Preserve workflow IDs and root task IDs.
- Prepare records that future agents can resume.
- Validate subtask plan keys, dependencies, and cycles.
- Summarize plans by assigned agent and task type.
- Preserve future model routing, context, output, and pointer strategy fields.

## Non-Responsibilities

The Subtask Manager must not:

- Execute subtasks.
- Call models.
- Edit project files.
- Run shell commands.
- Approve work.
- Perform security scanning.
- Decide final model assignments.

## Default Skeleton Subtasks

The current deterministic plan creates these generic phases:

1. Analyze requirements.
2. Map files and architecture.
3. Implement core change.
4. Integrate change.
5. Validate result.
6. Create report.

These are structure placeholders, not executed work.

## Future Connections

The Subtask Manager will later connect to:

- `ModelRouter` for task-level and subtask-level model choices.
- `ContextManager` for splitting large tasks into small model contexts.
- Output splitting for models with small response limits.
- `PointerRegistry` for precise file, function, class, and code-region targets.
- `WorkflowRegistry` for continuation across sessions.
- `SQLiteMemory` for global and per-agent memory.

## Efficiency Mechanisms

- Deterministic subtasks make early testing repeatable.
- Plan validation catches broken dependencies before graph creation.
- Two-pass graph creation allows dependencies to point to subtasks in any order.
- Strategy fields prepare for context splitting and output splitting without
  forcing those systems into this module.

## Small-Context Model Benefit

Small-context models cannot reliably hold an entire large project and a big task
in one prompt. Subtasks let the platform divide work into smaller pieces that
can be planned, routed, validated, and resumed independently.


## Agent-Specific Strategy Support

The Subtask Manager can use the Agent Strategy Registry.

When an agent name is provided, the Subtask Manager should create subtasks from that agent's strategy instead of using the generic default template.

Examples:

- developer_agent creates coding, mapping, patch-design, validation, and reporting subtasks.
- security_agent creates scope, control-mapping, safe-check planning, and remediation subtasks.
- anti_bot_resilience_agent creates defensive token, session, rate-limit, and backend-validation subtasks.
- terminal_agent creates command-intent, policy-check, and output-summary subtasks.

This keeps global task tracking separate from agent-specific planning logic.
