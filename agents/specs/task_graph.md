# Task Graph

## Purpose

The Task Graph records parent tasks, subtasks, dependencies, status, reports,
and future edit pointers for a workflow.

It is a planning and tracking structure only.

## Responsibilities

- Store a root task for a workflow.
- Store subtasks as task nodes.
- Store dependency links between nodes.
- Track status for each task or subtask.
- Track validation status.
- Track model route placeholders for future per-task routing.
- Track report paths for every task or subtask.
- Track pointer IDs for future file, function, class, or code-region edits.
- Save and load graph records as JSON files.
- Validate node statuses, task types, dependencies, and graph consistency.
- Detect dependency cycles before saving invalid graph state.
- Return ready nodes whose dependencies are completed.
- Return graph summaries for reports and workflow continuation.

## Non-Responsibilities

The Task Graph must not:

- Execute tasks.
- Call models.
- Edit files.
- Run shell commands.
- Approve work.
- Bypass policy.

## Future Connections

The Task Graph will later connect to:

- ModelRouter for model profile assignment per node.
- SubtaskManager for deterministic or model-assisted task splitting.
- ContextManager for small-context model input splitting.
- PointerRegistry for precise edit targets.
- WorkflowRegistry for workflow-level history.
- SQLiteMemory for durable task memory.
- Validation runners for per-node validation status.

## Efficiency Mechanisms

- Ready-node detection lets future executors run only unblocked work.
- Topological ordering lets future agents process tasks in dependency-safe order.
- Cycle detection prevents impossible workflows.
- Status summaries make reports cheap to generate.
- Model route placeholders avoid hardcoding model choices into graph logic.

## Status Values

Recommended node statuses:

- pending
- in_progress
- completed
- failed
- blocked
- skipped

## Dependency Types

Recommended dependency types:

- blocks
- requires
- informs

## Storage

Task graph runtime files are stored under:

workflows/task_graphs/

The registry index is:

workflows/task_graphs/registry.json

Runtime JSON files should not be committed.
