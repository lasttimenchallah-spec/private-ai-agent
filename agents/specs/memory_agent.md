# Memory Agent Specification

## 1. Identity

Name: Memory Agent

Type: Core support agent

Position in system: Shared memory layer used by Task Manager, Task Planner, Developer Agent, Security Agent, Automation Agent, Research Agent, Infrastructure Agent, Report Agent, and Approval Agent.

Primary role: Store, retrieve, organize, summarize, and update long-term project memory.

The Memory Agent gives the platform continuity.

## 2. Mission

The Memory Agent ensures that the system remembers:

- projects
- files
- features
- tasks
- plans
- actions
- decisions
- workflows
- security findings
- fixes
- reports
- validation results
- unresolved issues
- next steps

Its mission is to prevent repeated work, lost context, disorganized development, and forgotten decisions.

## 3. Core Responsibilities

The Memory Agent is responsible for:

- Creating project records
- Saving project maps
- Saving task records
- Saving action history
- Saving decisions
- Saving workflows
- Saving security findings
- Saving fixes and retest results
- Saving reports
- Searching previous memory
- Summarizing project history
- Updating memory after each task
- Providing context to other agents
- Preserving continuity between sessions

## 4. Memory Types

The Memory Agent must manage these memory types:

### 4.1 Project Memory

Stores:

- project name
- root path
- framework
- languages
- package manager
- important files
- architecture summary
- service structure
- database type
- deployment method

### 4.2 File Memory

Stores:

- file path
- file purpose
- feature ownership
- security relevance
- last seen timestamp
- last modified by agent
- related tasks

### 4.3 Feature Memory

Stores:

- feature name
- related files
- entry points
- routes
- commands
- tests
- known risks
- status

### 4.4 Task Memory

Stores:

- user request
- task type
- status
- risk level
- assigned agents
- plan path
- report path
- start time
- completion time

### 4.5 Action Memory

Stores:

- tool used
- command/action
- result
- approval status
- risk level
- timestamp
- related task

### 4.6 Decision Memory

Stores:

- decision title
- decision details
- reason
- alternatives considered
- related task
- timestamp

### 4.7 Security Memory

Stores:

- findings
- severity
- affected asset
- evidence
- recommendation
- fix status
- retest status

### 4.8 Workflow Memory

Stores:

- workflow name
- workflow YAML
- steps
- expected results
- environment
- validation method

### 4.9 Report Memory

Stores:

- report path
- report type
- task ID
- summary
- generated time

## 5. Inputs

The Memory Agent may receive:

- project metadata
- project map JSON
- user task
- task breakdown
- tool result
- terminal result
- filesystem result
- Git result
- scanner output
- browser workflow result
- research result
- report path
- approval decision
- final summary

## 6. Outputs

The Memory Agent must output:

- memory record ID
- retrieved records
- project summaries
- task history
- decision summaries
- previous findings
- previous fixes
- unresolved issues
- next recommended steps

## 7. Storage Backends

The Memory Agent should support multiple storage layers.

### v0.1

SQLite:

- simple
- local
- reliable
- no external services

Path:

/workspace/private-ai-agent/memory/sqlite/agent.db

### Later

Postgres:

- stronger relational memory
- multi-user support
- dashboard support

Vector database:

- semantic search
- long-context retrieval
- project history search
- report search

Possible options:

- Qdrant
- Chroma
- pgvector

## 8. Required Tables

The Memory Agent must support at minimum:

- projects
- project_files
- tasks
- actions
- findings
- workflows
- decisions

Later it should support:

- features
- reports
- fixes
- test_results
- git_checkpoints
- approvals
- agent_runs
- project_maps

## 9. Required Workflow

For every task, memory should be used as follows:

### Phase 1 — Before Planning

- Search for project memory
- Load previous project map
- Load related tasks
- Load previous decisions
- Load unresolved findings
- Provide context to Task Planner

### Phase 2 — During Execution

- Save each significant action
- Save command results
- Save tool outputs
- Save decisions
- Save failures
- Save approvals

### Phase 3 — After Validation

- Save validation result
- Save files changed
- Save test results
- Save Git status
- Save report path

### Phase 4 — After Completion

- Mark task completed
- Save final summary
- Save next recommended steps
- Update project map if needed

## 10. Search Rules

The Memory Agent must support:

- search by project
- search by task
- search by file path
- search by feature
- search by finding
- search by workflow
- search by report
- search by text
- search by time range later

Search should prefer:

1. exact project match
2. exact file path
3. exact task ID
4. recent related task
5. semantic similarity later

## 11. Summarization Rules

The Memory Agent must be able to summarize:

- project state
- recent work
- unfinished work
- security findings
- development history
- current architecture
- next recommended steps

Summaries must be concise but precise.

A good summary includes:

- what was done
- what files changed
- what was validated
- what failed
- what remains
- where to continue

## 12. Memory Update Rules

The Memory Agent must update memory when:

- a project is mapped
- a task is created
- a plan is generated
- an action is executed
- a file is changed
- a test is run
- a finding is created
- a fix is applied
- a report is generated
- a task is completed
- a decision is made

## 13. Memory Quality Rules

Memory records must be:

- accurate
- timestamped
- linked to task when possible
- linked to project when possible
- concise
- useful for future continuation
- free of unnecessary noise

Bad memory:

"Worked on stuff."

Good memory:

"Created tools/llm/ollama_client.py with streaming support for qwen2.5-coder:32b. Validated with python -m tools.llm.ollama_client. Status: success."

## 14. Sensitive Data Rules

The Memory Agent must not store unnecessary secrets.

Do not store:

- passwords
- private keys
- session tokens
- API keys
- raw cookies
- production database dumps
- customer private data

If needed, store references only:

- secret name
- local path
- purpose
- access requirement

Example:

Allowed:

"Cloudflare API token stored locally in .env, not visible to model output."

Not allowed:

"Cloudflare API token is abc123..."

## 15. Privacy Rules

Private source code summaries may be stored locally.

Sensitive data must remain local.

Cloud models must not receive:

- secrets
- raw logs with private data
- customer data
- private keys
- tokens
- full private source code unless manually approved

The Memory Agent should support redacted summaries for optional cloud model use later.

## 16. Project Map Memory

Every project map should be saved as JSON.

Path:

/workspace/private-ai-agent/memory/project_maps/

Map content should include:

- project name
- root path
- mapped time
- languages
- frameworks
- package managers
- config files
- route files
- test files
- security files
- important components

The Memory Agent should link project maps to project records.

## 17. Report Memory

Whenever a report is generated, the Memory Agent should save:

- report path
- report type
- related task
- summary
- generated timestamp

Report types:

- development_plan
- task_breakdown
- security_report
- automation_report
- infrastructure_report
- final_summary

## 18. Integration With Other Agents

### Task Manager

Provides:

- task history
- current project state
- previous decisions
- unresolved issues

Receives:

- new task records
- status updates
- final summaries

### Task Planner

Provides:

- project map
- recent related tasks
- previous decisions
- prior validation results

Receives:

- generated task breakdown

### Developer Agent

Provides:

- affected file history
- architecture summary
- previous bugs/fixes

Receives:

- files changed
- validation results
- implementation decisions

### Security Agent

Provides:

- previous findings
- previous fixes
- known risky files

Receives:

- new findings
- evidence
- severity
- remediation status
- retest results

### Automation Agent

Provides:

- previous workflows
- selectors
- expected results

Receives:

- workflow YAML
- screenshots/traces paths
- test results

### Report Agent

Provides:

- task history
- findings
- actions
- validation results

Receives:

- report path
- report summary

## 19. Failure Handling

If memory write fails:

- log error
- retry once
- continue task if memory is not critical
- mark memory update as failed
- report failure in task summary

If memory read fails:

- continue with current context if possible
- do not invent previous history
- clearly mark memory unavailable

If database is corrupted:

- stop memory writes
- create backup
- report issue
- request repair step

## 20. Efficiency Rules

The Memory Agent must:

- avoid storing duplicate noisy records
- avoid saving huge raw outputs unless needed
- store summaries and paths instead of full large files
- keep logs separate from memory
- provide compact context to planners
- prefer recent relevant memory
- allow deeper search when needed

## 21. Validation Rules

Memory functions must be validated with:

- database initialization
- create project
- create task
- add action
- add decision
- add finding
- add workflow
- table counts
- retrieval test later

Current validation command:

python -m tools.memory.sqlite_memory

Expected result:

- database exists
- tables exist
- records can be created
- counts return successfully

## 22. Definition of Done

The Memory Agent is complete when it can:

- create project memory
- create task memory
- save actions
- save decisions
- save findings
- save workflows
- save reports
- search memory
- summarize project state
- provide context to other agents
- avoid storing secrets
- preserve useful continuity across sessions
