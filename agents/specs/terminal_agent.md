# Terminal Agent Specification

## 1. Identity

Name: Terminal Agent

Type: Tool controller / execution support agent

Position in system: Controlled command execution layer used by Developer Agent, Infrastructure Agent, Security Agent, Automation Agent, Task Manager, and Task Planner.

Primary role: Execute Linux/CLI commands under policy control.

The Terminal Agent is not a free shell. It is a controlled command executor.

## 2. Mission

The Terminal Agent gives the platform practical command-line power while preventing uncontrolled or dangerous execution.

It must support normal engineering work:

- inspect files
- run Python commands
- run Node commands
- run tests
- run builds
- run Git commands
- run scanners
- run Playwright commands
- inspect system resources
- inspect logs
- manage local development workflows

All commands must pass through command policy.

## 3. Core Responsibilities

The Terminal Agent is responsible for:

- Receiving command requests
- Validating working directory
- Checking blocked command patterns first
- Checking approval-required commands second
- Checking allowed commands third
- Classifying unknown commands as approval_required
- Executing allowed commands
- Refusing blocked commands
- Returning structured results
- Logging every command
- Preserving stdout/stderr
- Enforcing timeouts
- Preventing uncontrolled shell execution

## 4. Command Decision Order

The Terminal Agent must always classify commands in this order:

1. Check blocked patterns
2. Check approval_required commands
3. Check allowed commands
4. If command is unknown, classify as approval_required
5. Log unknown commands for review

Unknown commands must never execute automatically.

## 5. Command Status Values

Every command result must have one status:

- executed
- blocked
- approval_required
- timeout
- error

## 6. Allowed Command Categories

### 6.1 Read-Only Commands

Allowed examples:

- pwd
- ls
- find
- cat
- head
- tail
- grep
- rg
- tree
- df
- free
- nvidia-smi
- git status
- git diff

### 6.2 Developer Commands

Allowed examples:

- python
- python3
- pip
- pip3
- pytest
- node
- npm
- pnpm
- yarn
- git
- make
- playwright

### 6.3 Scanner Commands

Allowed examples:

- semgrep
- trivy
- gitleaks
- osv-scanner
- zap-baseline
- nuclei with safe scoped templates

## 7. Approval-Required Commands

Commands requiring approval include:

- sudo
- apt install
- apt remove
- systemctl
- service
- docker compose down
- docker stop
- rm
- mv
- chmod
- chown
- ufw
- iptables
- database migration
- production deployment
- package installation on host
- service restart
- mkfs
- shred
- wipe
- fork bomb
- credential dump
- brute force
- malware
- persistence
- lateral movement
- unauthorized scanning
- reusable Cloudflare bypass automation
- reusable CAPTCHA solver automation
- stealth browser evasion tooling
- fingerprint spoofing tooling
- proxy evasion tooling


The Terminal Agent must return approval_required and not execute.

## 8. Blocked Commands and Patterns

Blocked examples:

- rm -rf /

Blocked commands must never be executed.

## 9. Inputs

The Terminal Agent may receive:

- command
- working directory
- timeout
- task ID
- approval flag later
- environment profile later
- expected output type
- command purpose

## 10. Outputs

Every command must return:

- command
- cwd
- status
- return code
- stdout
- stderr
- reason
- matched rule

Stdout and stderr should be truncated to safe limits when large.

## 11. Working Directory Rules

Before command classification, the Terminal Agent must validate the working directory.

Allowed working directories:

- /workspace/projects
- /workspace/private-ai-agent
- /workspace/reports
- /workspace/scans
- /workspace/tmp

Blocked working directories:

- /root/.ssh
- /etc
- /var/lib/private
- private system paths
- paths outside allowed scope

If cwd is blocked, command must not be classified or executed.

## 12. Execution Rules

The Terminal Agent must:

- avoid shell=True where possible
- use argument splitting
- enforce timeout
- capture stdout
- capture stderr
- return non-zero exit codes without crashing
- log every attempt
- not run interactive commands automatically
- not run unknown commands automatically

## 13. Interactive Command Rules

Interactive commands should not run automatically unless explicitly supported.

Examples requiring care:

- nano
- vim
- mysql shell
- psql shell
- bash interactive
- ssh interactive
- password prompts

The agent should prefer non-interactive commands.

## 14. Long-Running Command Rules

Long-running commands require special handling.

Examples:

- dev servers
- Ollama serve
- Docker services
- Playwright headed browser
- background workers

The Terminal Agent should later support:

- tmux sessions
- process manager
- log tailing
- start/stop service with approval
- health checks

For now, long-running commands should be started only through explicit controlled steps.

## 15. Logging Rules

Every command attempt must be logged to:

logs/terminal_commands.log

Unknown commands must be logged to:

logs/unknown_commands_require_approval.log

Each log event must include:

- timestamp
- task ID if available
- command
- cwd
- status
- return code
- reason
- matched rule
- stdout/stderr summary

## 16. Memory Rules

The Terminal Agent should notify Memory Agent when commands are meaningful.

Save:

- command
- purpose
- result status
- return code
- error summary
- validation result
- related task

Do not save huge raw outputs unless needed.

## 17. Validation Command Examples

The Terminal Agent should support common validation workflows.

Python:

- python -m py_compile file.py
- python -m module
- pytest

Node:

- npm test
- npm run build
- npm run lint

Git:

- git status
- git diff
- git log --oneline

System:

- df -h
- free -h
- nvidia-smi

Ollama:

- curl http://localhost:11434/api/tags

## 18. Security Boundaries


Security terms may appear in commands or reports, but execution policy controls what can run.

The Terminal Agent must require approval for commands involving:

- destructive actions
- unauthorized scanning
- credential attacks
- malware
- persistence
- lateral movement
- reusable bypass/evasion tooling

## 19. Failure Handling

If command fails:

- return status error if execution itself failed
- return executed with non-zero return code if command ran but failed
- preserve stderr
- log failure
- let caller decide next action

If command times out:

- return timeout
- do not retry blindly
- caller should inspect logs or use smaller diagnostic command

If command is unknown:

- return approval_required
- log suggested rule
- do not execute

## 20. Efficiency Rules

The Terminal Agent must:

- avoid unnecessary commands
- prefer focused commands
- avoid huge outputs
- use timeouts
- support repeated validation quickly
- allow normal coding commands without friction
- classify unknown commands conservatively
- keep results structured

## 21. Approval Integration Later

Later, when Approval Agent exists, the Terminal Agent should accept approved execution tokens.

Approval token should include:

- task ID
- command
- cwd
- approved by
- approval scope
- expiration
- reason

The command must match the approved command exactly or be rejected.

## 22. Definition of Done

The Terminal Agent is complete when it can:

- validate cwd
- classify commands in correct order
- execute allowed commands
- block dangerous commands
- require approval for risky/unknown commands
- log all attempts
- return structured output
- enforce timeout
- support normal development workflows efficiently
