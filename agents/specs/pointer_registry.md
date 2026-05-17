# Pointer Registry

## Purpose

The Pointer Registry records exact edit targets for tasks and subtasks.

A pointer tells the platform where future work should happen.

Examples:

- file path
- function name
- class name
- method name
- line range
- anchor ID
- owning task
- owning subtask
- validation status

The Pointer Registry is planning and tracking only.

## Responsibilities

- Create pointer records for files, functions, classes, methods, and regions.
- Link pointers to workflows, tasks, subtasks, task graphs, and task nodes.
- Track pointer status.
- Track validation status.
- Attach reports to pointers.
- Relate pointers to other pointers.
- List pointers by workflow, task, subtask, node, file, status, or target type.
- Save and load pointer registries as JSON files.
- Provide summaries for reports and workflow continuation.
- Optionally scan Python files with AST to create function and class pointer candidates.

## Non-Responsibilities

The Pointer Registry must not:

- Edit files.
- Delete files.
- Execute commands.
- Call models.
- Approve work.
- Bypass policy.
- Perform security scanning.

## Why It Matters

Without pointers, an agent may modify too much code.

With pointers, the platform can update only the required target.

Example:

A project has four functions:

- Function A handles login.
- Function B detects errors.
- Function C repairs errors.
- Function D saves workflow results.

If Function B fails, the platform should know to edit Function B only.

The Pointer Registry makes that possible.

## Pointer Fields

A pointer should record:

- pointer_id
- workflow_id
- task_id
- subtask_id
- graph_id
- node_id
- project_path
- file_path
- target_type
- target_name
- anchor_id
- line_start
- line_end
- purpose
- edit_policy
- owner_agent
- status
- validation_status
- report_paths
- related_pointer_ids
- metadata
- created_at
- updated_at

## Target Types

Recommended target types:

- file
- function
- class
- method
- region
- config
- test
- documentation
- unknown

## Pointer Status Values

Recommended statuses:

- planned
- active
- completed
- failed
- blocked
- stale

## Validation Status Values

Recommended validation statuses:

- not_run
- pending
- passed
- failed
- skipped

## Future Connections

The Pointer Registry will later connect to:

- TaskGraph
- SubtaskManager
- ContextManager
- ModelRouter
- DeveloperAgent
- FilesystemAgent
- GitAgent
- ValidationRunner
- WorkflowRegistry
- SQLiteMemory

## Small-Context Model Benefit

Small-context models cannot always understand or rewrite a whole file safely.

Pointers let the platform provide only the exact target area as context.

This helps smaller models work on large projects because each model session can focus on one precise target.

## Storage

Pointer runtime files are stored under:

workflows/pointers/

The registry index is:

workflows/pointers/registry.json

Runtime JSON files should not be committed.
