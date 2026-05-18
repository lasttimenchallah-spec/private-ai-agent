# Agent Strategy Registry

## Purpose

The Agent Strategy Registry defines agent-specific planning logic.

The platform must not use the same task manager, subtask manager, pointer strategy,
workflow stages, memory schema, validation method, or risk profile for every agent.

Different agents need different behavior.

## Required Agent Coverage

The registry must cover all current agents:

- anti_bot_agent
- anti_bot_resilience_agent
- approval_agent
- automation_agent
- browser_driver_agent
- developer_agent
- discovery_agent
- filesystem_agent
- git_agent
- infrastructure_agent
- mcp_agent
- memory_agent
- orchestrator_agent
- policy_agent
- report_agent
- research_agent
- security_agent
- task_manager_agent
- task_planner_agent
- terminal_agent
- vulnerability_agent

## Core Idea

Global managers coordinate the system.

Agent-specific strategies define how each agent thinks and works.

Global layer:

- TaskGraph
- SubtaskManager
- PointerRegistry
- WorkflowRegistry
- Memory
- ModelRouter
- ExecutionLoop

Agent-specific layer:

- Developer strategy
- Security strategy
- Vulnerability strategy
- Anti-bot strategy
- Anti-bot resilience strategy
- Terminal strategy
- Browser strategy
- Automation strategy
- Discovery strategy
- Research strategy
- Infrastructure strategy
- Report strategy
- Policy strategy
- Approval strategy
- MCP strategy
- Git strategy
- Filesystem strategy
- Memory strategy
- Task manager strategy
- Task planner strategy
- Orchestrator strategy

## Why This Matters

A Developer Agent and a Security Agent do not plan work the same way.

Developer Agent examples:

- analyze requirements
- map files
- design patch
- implement
- validate tests
- document

Security Agent examples:

- confirm authorized scope
- map controls
- plan safe checks
- collect evidence
- create remediation report

Vulnerability Agent examples:

- confirm authorized scope
- classify finding
- map safe evidence
- analyze severity
- write remediation plan

Anti-Bot Agent examples:

- confirm protected workflow scope
- map workflow validation points
- review backend validation
- create defensive report

Terminal Agent examples:

- parse command intent
- check policy
- capture stdout and stderr later
- summarize output

Browser Agent examples:

- define browser goal
- map page state
- plan allowed interaction
- capture workflow result

## Strategy Fields

Each agent strategy defines:

- agent_name
- supported_task_types
- workflow_stages
- subtask_templates
- pointer_strategy
- memory_strategy
- validation_methods
- risk_profile
- model_routing preferences
- notes

## Model Routing

The registry does not hardcode final models.

It only defines preferences such as:

- preferred_profiles
- fallback_profiles
- selection levels
- manual override allowed

Model selection can happen at:

- workflow level
- agent level
- task level
- subtask level

## Pointer Strategies

Each agent can use different pointer types.

Developer Agent:

- file
- function
- class
- method
- test
- config

Security and Vulnerability Agents:

- config
- policy section
- evidence section
- remediation section

Terminal Agent:

- command target
- output record
- file path

Report Agent:

- report section
- artifact index

## Non-Responsibilities

The Agent Strategy Registry must not:

- execute tasks
- edit files
- call models
- approve work
- run shell commands
- bypass policy

It is a planning and configuration layer only.

## Future Connections

The Agent Strategy Registry will later connect to:

- SubtaskManager
- TaskGraph
- PointerRegistry
- ModelRouter
- WorkflowRegistry
- MemoryManager
- Agent-specific workflow managers
- Agent-specific memory managers
- Agent-specific validation runners

## Small-Context Model Benefit

Agent-specific strategies help divide large work into the right type of subtasks.

This lets smaller models handle large projects because the system can provide:

- smaller subtask context
- precise pointer targets
- agent-specific validation
- resumable workflow state
