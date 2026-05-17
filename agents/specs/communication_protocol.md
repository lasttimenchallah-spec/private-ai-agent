# Agent Communication Protocol Specification

## Mission

Define how agents pass work between each other clearly and efficiently.

## Required Handoff Fields

Every handoff should include:

- task_id
- workflow_id
- source_agent
- target_agent
- project_path
- goal
- current_phase
- context_summary
- input_artifacts
- expected_output
- risk_level
- model_profile
- provider
- backend_type
- validation_method
- report_path
- memory_update_required

## Rules

Agents must:

- pass concise context
- include relevant file paths
- include expected validation
- include approval points
- include model route used
- include output format
- log handoffs
- update workflow registry

## Definition of Done

Communication is correct when the next agent can continue without guessing missing context.
