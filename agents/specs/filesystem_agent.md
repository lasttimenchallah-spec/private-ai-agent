# Filesystem Agent Specification

## 1. Identity

Name: Filesystem Agent

Type: Tool controller / execution support agent

Position in system: Controlled file access layer used by Developer Agent, Task Planner, Automation Agent, Security Agent, Report Agent, and Infrastructure Agent.

Primary role: Provide safe, scoped, logged access to project files and directories.

The Filesystem Agent is not a planner. It performs controlled file operations requested by higher-level agents.

## 2. Mission

The Filesystem Agent allows the platform to work with code and project files efficiently while preventing accidental or unsafe file access.

It must support normal development needs:

- create files
- read files
- edit files
- replace text
- append text
- delete files with approval
- create directories
- delete directories with approval
- list directories
- search text
- inspect project structure

All operations must respect scope policy.

## 3. Core Responsibilities

The Filesystem Agent is responsible for:

- Validating file paths
- Enforcing allowed workspace paths
- Blocking sensitive paths
- Reading text files
- Writing files
- Creating files
- Editing files
- Replacing text
- Appending text
- Creating directories
- Listing directories
- Searching text
- Requesting approval before deletion
- Logging all file actions
- Returning structured results

## 4. Allowed Operations

Allowed by default inside approved workspace paths:

- list_dir
- create_dir
- read_file
- write_file
- append_file
- replace_text
- search_text

Approval required:

- delete_file
- delete_dir
- destructive overwrite of large files
- mass file changes
- editing sensitive configuration files

Blocked:

- reading private SSH keys
- reading /etc/shadow
- reading /root/.ssh
- accessing paths outside allowed scope
- modifying system paths
- deleting outside allowed workspace

## 5. Inputs

The Filesystem Agent may receive:

- action name
- file path
- directory path
- old text
- new text
- content
- search query
- max result count
- approval flag
- task ID
- project path

## 6. Outputs

Every operation must return:

- action
- path
- status
- reason
- content if applicable
- error if applicable

Status values:

- success
- error
- blocked
- approval_required

## 7. Path Validation Rules

Before every operation:

1. Resolve the requested path.
2. Check against blocked paths.
3. Check against allowed local paths.
4. Reject paths outside scope.
5. Reject sensitive paths.
6. Log the decision.

Allowed paths are defined in:

/workspace/private-ai-agent/policies/scope_policy.yaml

Typical allowed paths:

- /workspace/projects
- /workspace/private-ai-agent
- /workspace/reports
- /workspace/scans
- /workspace/tmp

Typical blocked paths:

- /root/.ssh
- /etc/shadow
- /etc/passwd
- /var/lib/private
- /home/*/.ssh

## 8. File Reading Rules

The Filesystem Agent may read text files inside allowed paths.

Rules:

- Use safe encoding handling.
- Limit maximum characters for large files.
- Avoid reading binary files as text.
- Return clear error if file does not exist.
- Return clear error if path is not a file.
- Do not expose secrets unless approved and required.

Binary-like extensions should be skipped by text search:

- .png
- .jpg
- .jpeg
- .gif
- .webp
- .zip
- .tar
- .gz
- .bin
- .sqlite
- .db

## 9. File Writing Rules

The Filesystem Agent may write files inside allowed paths.

Rules:

- Create parent directories if needed.
- Preserve UTF-8.
- Log the action.
- For large destructive overwrites, require approval later.
- Do not write outside allowed paths.
- Do not write secrets to reports/logs.

## 10. Editing Rules

Supported edit operations:

- replace exact text
- append text
- full write
- create file

Future edit operations:

- patch by line range
- patch by unified diff
- AST-aware code edit
- multi-file patch
- rollback previous edit

For replace_text:

- If old text is not found, return error.
- Do not silently modify unrelated text.
- Log success or failure.

## 11. Directory Rules

Allowed:

- list directory
- create directory

Approval required:

- delete directory

Delete directory rules:

- Must be inside allowed path.
- Must not be project root unless explicit approval.
- Must not delete /workspace/private-ai-agent.
- Must not delete /workspace/projects.
- Must log deletion.

## 12. Search Rules

Search should:

- operate only inside allowed roots
- skip ignored directories
- skip binary files
- return matching file paths
- limit max results
- avoid scanning huge folders unnecessarily

Ignored directories should include:

- .git
- .venv
- venv
- node_modules
- __pycache__
- dist
- build
- .next
- vendor
- coverage

Search should support later:

- file name search
- text search
- extension filter
- regex search
- semantic search through vector memory

## 13. Logging Rules

Every filesystem action must be logged to:

logs/filesystem_actions.log

Log event must include:

- timestamp
- action
- path
- status
- reason
- task ID if available
- content omitted or truncated

The log must not store full secrets or large file contents.

## 14. Memory Rules

The Filesystem Agent should notify Memory Agent when:

- new important files are created
- project files are edited
- security-sensitive files are changed
- workflow files are created
- report files are created
- config files are changed

Memory should store summaries, not huge raw contents.

## 15. Security-Sensitive Files

The Filesystem Agent should treat these as sensitive:

- .env
- .env.*
- secrets files
- private keys
- deployment configs
- auth/session files
- database configs
- Cloudflare/API configs
- production config files

Reading or editing may require approval depending on policy.

## 16. Development Efficiency Rules

The Filesystem Agent should support efficient coding work by:

- allowing quick reads
- allowing precise text replacements
- allowing file creation
- allowing directory creation
- supporting search
- returning concise structured output
- not blocking normal project edits
- leaving safety to path/policy/approval checks

It should not make normal local coding slow or difficult.

## 17. Error Handling

If operation fails:

- return status error
- include clear reason
- do not crash caller
- log failure
- preserve existing file content if possible

If path is blocked:

- return status blocked
- include policy reason
- log blocked attempt

If deletion is requested without approval:

- return approval_required
- do not delete anything

## 18. Handoff Rules

The Filesystem Agent receives requests from:

- Developer Agent
- Automation Agent
- Security Agent
- Report Agent
- Infrastructure Agent
- Task Manager

It returns structured results to the caller.

It does not decide project strategy.

## 19. Approval Points

Approval required for:

- delete file
- delete directory
- mass replace
- editing secrets
- destructive overwrite
- changing production config
- modifying deployment scripts if production impact exists

## 20. Definition of Done

The Filesystem Agent is complete when it can:

- validate paths
- block sensitive paths
- list directories
- create directories
- read files
- write files
- append files
- replace text
- search text
- require approval for deletion
- delete files/directories only when approved
- log all operations
- support efficient coding workflows
