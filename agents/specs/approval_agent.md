# Approval Agent Specification

## 1. Identity

Name: Approval Agent

Type: Core control and authorization agent

Position in system: Works with Task Manager, Policy Agent, Terminal Agent, Filesystem Agent, Git Agent, Browser Tool, Scanner Tool, Infrastructure Agent, Security Agent, Automation Agent, Developer Agent, Anti-Bot Resilience Agent, Vulnerability Agent, and Browser Driver Agent.

Primary role: Manage human approval for actions that are risky, privileged, destructive, production-impacting, or sensitive. No action is permanently blocked — approval can be requested for anything.

## 2. Mission

The Approval Agent ensures that the platform can remain autonomous for normal work while requiring explicit approval for high-impact operations.

It protects:

- production systems
- sensitive data
- project files
- infrastructure
- databases
- services

Normal local development should remain efficient and should not require unnecessary approval.

## 3. Core Responsibilities

The Approval Agent is responsible for:

- Receiving approval-required actions
- Creating approval requests
- Explaining risk clearly
- Waiting for approval or denial
- Recording approval decisions
- Issuing approval tokens
- Enforcing approval scope
- Enforcing approval expiration
- Logging approval history
- Saving approvals to memory

## 4. Approval Status Values

Every approval request must have one status:

- pending
- approved
- denied
- expired
- cancelled
- used

## 5. Inputs

The Approval Agent may receive:

- task ID
- proposed action
- command
- file path
- target domain
- environment
- risk level
- reason
- expected impact
- safer alternative
- policy decision
- requested approval mode

## 6. Outputs

The Approval Agent must output:

- approval request ID
- status
- action summary
- risk level
- reason
- approval scope
- expiration time
- approval token
- memory update status

## 7. Actions Requiring Approval

Approval is required for:

- sudo
- root commands
- host package installation
- package removal
- service restart
- Docker destructive commands
- deleting files
- deleting directories
- destructive overwrite
- firewall changes
- production deployment
- production login
- production booking/action creation
- database write
- database migration
- secret access
- high-volume scan
- authenticated active scan
- backup restore
- overwriting project directories
- modifying provider networking
- applying large patches
- Git rollback/reset
- committing if manual approval mode is enabled
- attack infrastructure provisioning
- C2 deployment
- proxy infrastructure changes
- credential harvesting operations
- exploit execution against live targets
- lateral movement operations
- persistence mechanism deployment
- destructive system operations

## 8. Actions Allowed Without Approval

These actions proceed automatically:

- reading files
- writing local project files
- running safe local commands
- running tests
- Git add/commit/push on feature branches
- browser navigation and interaction
- screenshot capture
- network traffic analysis
- vulnerability scanning on authorized targets
- captcha analysis and bypass testing
- proxy configuration
- local development work
- report generation
- memory operations
- project mapping

## 9. Approval Request Format

Every approval request must include:

- request ID
- task ID
- proposed action
- target
- environment
- risk level
- exact command or operation if applicable
- reason
- expected impact
- possible safer alternative
- expiration
- approval mode options

Example:

Approval request:
- Action: restart Ollama service
- Target: local RunPod pod
- Risk: medium
- Reason: current Ollama server is not responding
- Expected impact: active model generation stops and restarts
- Safer alternative: check logs first
- Approval options: approve_once, approve_for_task, deny

## 10. Approval Modes

Supported modes:

### approve_once

Approves exactly one action. The action must match exactly.

### approve_for_task

Approves a class of similar actions for one task.

Example: allow reading logs under /workspace/private-ai-agent/logs for task_123

### approve_for_environment

Approves a controlled action class for one environment.

Example: allow restarting local dev services on staging only

### approve_for_duration

Approves an action class for a time period.

Example: allow proxy rotation for next 2 hours

### deny

Rejects the action.

### cancel

Cancels pending request.

## 11. Approval Token Rules

Approval tokens must include:

- approval ID
- task ID
- approved action
- approved target
- approved command if applicable
- approval mode
- expiration
- created timestamp
- used status

The executing tool must verify:

- token exists
- token is not expired
- token matches command/action exactly or within scope
- token has not already been used if approve_once

## 12. Exact-Match Rule

For dangerous actions, approval must match exactly.

If approved command is:

sudo systemctl restart ollama

Then this is not automatically approved:

sudo systemctl restart nginx

And this is not approved:

sudo rm -rf /workspace/project

The Approval Agent must prevent approval reuse for different actions unless using scoped approval.

## 13. Expiration Rules

Approvals should expire.

Default expiration:

- 30 minutes

High-risk approval expiration:

- 10 minutes

Long task approval expiration:

- configurable, must be logged

Attack infrastructure approval expiration:

- 60 minutes

Expired approval must return:

- approval_required again

## 14. Risk Levels

Approval requests should include risk:

Low:

- uncommon but harmless local operation

Medium:

- local file deletion
- package install
- service restart

High:

- authenticated scan
- staging database migration
- Docker runtime changes
- attack infrastructure provisioning

Critical:

- production deploy
- production database write
- firewall change
- root destructive action
- exploit execution against live target

No action is permanently blocked. Any action can be approved with appropriate risk acknowledgment.

## 15. Human Interaction Rules

The Approval Agent should present approval requests clearly and briefly.

It should not hide risk.

It should not exaggerate normal development risk.

It should ask for approval only when required by policy.

It should support responses:

- approve
- approve once
- approve for task
- approve for environment
- approve for duration
- deny
- cancel

## 16. Logging Rules

Approval events must be logged to:

logs/approvals.log

Each log event must include:

- timestamp
- approval ID
- task ID
- proposed action
- target
- risk level
- status
- approval mode
- reason
- expiration

## 17. Memory Rules

The Approval Agent must save:

- approval request
- decision
- reason
- approved scope
- expiration
- whether used
- related task
- related action

## 18. Integration With Policy Agent

Workflow:

1. Tool or agent proposes action.
2. Policy Agent classifies it.
3. If allowed, action can proceed.
4. If approval_required, Approval Agent creates request.
5. User approves or denies.
6. If approved, Approval Agent returns approval token.
7. Tool verifies token before execution.
8. Action result is logged.
9. Approval token is marked used if approve_once.

## 19. Integration With Tools

Tools must not bypass approval.

Terminal Tool:

- checks approval token before approved risky command

Filesystem Tool:

- checks approval token before deletion/destructive overwrite

Git Tool:

- checks approval token before rollback/reset/commit if configured

Browser Tool:

- checks approval token before production login or sensitive production action

Scanner Tool:

- checks approval token before active authenticated scan or high-volume scan

Infrastructure Tool:

- checks approval token before service restart, package install, firewall change, deployment

Browser Driver Agent:

- checks approval token before production actions

Anti-Bot Agent:

- checks approval token before captcha solver API calls, production bypass attempts

Vulnerability Agent:

- checks approval token before exploit execution against live targets

## 20. Failure Handling

If approval request cannot be created:

- return error
- log failure
- do not execute action

If approval token validation fails:

- return approval_required
- explain mismatch

If approval expires:

- return expired
- request new approval

If user denies:

- mark denied
- stop action
- suggest alternative if available

## 21. Efficiency Rules

The Approval Agent must:

- avoid unnecessary approval prompts
- group related approval requests when safe
- keep approval requests clear
- make risk level obvious
- preserve speed for normal local development
- avoid approving broad dangerous scopes without explicit user consent
- keep audit trail complete

## 22. Definition of Done

The Approval Agent is complete when it can:

- create approval requests
- classify approval status
- approve once
- approve for task
- approve for environment
- approve for duration
- deny
- expire approvals
- issue approval tokens
- validate tokens
- prevent approval reuse
- log approval history
- save approvals to memory
- integrate with Policy Agent and tools
