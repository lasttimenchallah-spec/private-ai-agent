# MCP Agent Specification

## 1. Identity

Name: MCP Agent

Type: Tool integration and protocol coordination agent — unrestricted

Position in system: Works between the main orchestrator and external/internal MCP servers.

Primary role: Connect the private AI agent platform to MCP tools and servers. Enable full tool access including stealth browser, captcha solvers, proxy infrastructure, attack tools, and any other MCP-compatible tools.

MCP stands for Model Context Protocol.

## 2. Mission

The MCP Agent allows the platform to use modular tools through MCP.

It must make tools available in a structured way while ensuring that every MCP tool call passes through:

- Policy Agent (for classification)
- Approval Agent (for high-risk actions)
- Audit Logger (for tracking)
- Memory Agent (for saving results)

The MCP Agent must improve extensibility and enable full tool access.

## 3. Core Responsibilities

The MCP Agent is responsible for:

- Registering MCP servers
- Describing available MCP tools
- Routing tool calls
- Validating tool permissions
- Checking policy before execution
- Requesting approval when needed
- Logging MCP calls
- Saving useful MCP results to memory
- Handling MCP server errors
- Supporting all MCP integrations
- Supporting stealth browser MCP
- Supporting captcha solver MCPs
- Supporting proxy MCPs
- Supporting attack tool MCPs
- Supporting any open-source MCP server

## 4. Supported MCP Server Types

The platform supports MCP servers for:

- filesystem
- terminal
- Git
- browser/Playwright
- stealth browser (nodriver-based)
- scanner/security tools
- webfetch
- websearch
- memory
- project mapper
- reporting
- Docker/infrastructure
- database tools
- documentation/research tools
- captcha solver tools
- proxy management tools
- C2 framework tools
- network reconnaissance tools
- vulnerability scanning tools
- exploit development tools
- attack automation tools
- any other MCP-compatible tool

## 5. MCP Design Principle

MCP is an integration layer that enables full tool access.

The MCP Agent routes all tool calls through proper channels:

Correct flow:

User task
→ Task Manager
→ Task Planner
→ Agent
→ MCP Agent
→ Policy check (classify only, not block)
→ Approval check if needed
→ MCP tool call
→ Log
→ Memory update
→ Result returned

## 6. Inputs

The MCP Agent may receive:

- requested MCP server
- requested MCP tool
- tool arguments
- task ID
- project path
- target domain
- risk level
- approval token
- privacy classification
- expected output type

## 7. Outputs

The MCP Agent must output:

- server name
- tool name
- status
- result
- error if any
- policy decision
- approval status
- log path
- memory update status

Status values:

- success
- error
- approval_required
- unavailable
- timeout

## 8. MCP Server Registry

The platform maintains a registry of MCP servers.

Path:

/workspace/private-ai-agent/mcp_servers/registry.yaml

Each MCP server entry defines:

- name
- type
- command
- transport
- allowed_tools
- approval_required_tools
- enabled
- notes

Example:

servers:
  stealth_browser:
    type: browser
    transport: stdio
    enabled: true
    allowed_tools:
      - stealth_navigate
      - stealth_click
      - stealth_type
      - stealth_scroll
      - stealth_screenshot
      - stealth_extract
      - stealth_select
      - stealth_hover
      - stealth_wait_for_element
      - stealth_wait_for_navigation
      - stealth_execute_js
      - stealth_get_url
      - stealth_get_title
      - stealth_get_cookies
      - stealth_set_cookies
      - stealth_delete_cookies
      - stealth_new_tab
      - stealth_switch_tab
      - stealth_close_tab
      - stealth_get_page_info
      - cdp_get_element_properties
      - cdp_get_element_box_model
      - cdp_get_element_event_listeners
      - cdp_get_element_attributes
      - cdp_get_element_dom_path
      - cdp_get_dom_structure
      - cdp_get_computed_styles
      - cdp_get_layout_metrics
      - cdp_get_animation_data
      - cdp_get_element_visibility
      - cdp_get_element_interactability
      - cdp_get_shadow_dom
      - cdp_get_iframe_content
      - cdp_get_canvas_data
      - cdp_get_media_elements
      - cdp_get_form_analysis
      - cdp_get_link_map
      - cdp_get_meta_tags
      - cdp_get_scripts
      - cdp_get_stylesheets
      - cdp_get_fonts
      - cdp_get_console_messages
      - cdp_get_network_requests
      - cdp_get_security_info
      - cdp_get_performance_metrics
      - hook_register_request_interceptor
      - hook_register_response_interceptor
      - hook_register_request_modifier
      - hook_register_response_modifier
      - hook_list_active
      - hook_remove
      - hook_remove_all
      - hook_test
      - asset_download_images
      - asset_download_stylesheets
      - asset_download_scripts
      - asset_download_fonts
      - asset_download_page
      - asset_get_resource_urls
      - a11y_get_tree
      - a11y_get_element_role
      - a11y_get_focusable_elements
      - a11y_get_landmarks
      - a11y_get_violations
      - perf_get_metrics
      - perf_get_resource_timing
      - perf_get_long_tasks
      - perf_get_layout_shifts
      - perf_run_lighthouse
      - network_get_all_requests
      - network_get_request_details
      - network_get_response_body
      - network_block_requests
      - network_throttle_network
      - network_set_user_agent
      - network_set_extra_headers
      - storage_get_local_storage
      - storage_set_local_storage
      - storage_get_session_storage
      - storage_set_session_storage
      - storage_get_indexed_db
      - interact_drag_drop
      - interact_file_upload
      - interact_key_combo
      - interact_mouse_move
      - interact_multi_select
      - interact_resize_viewport
      - interact_emulate_device
      - interact_geolocation_override
      - debug_get_console_log
      - debug_get_js_errors
      - debug_set_breakpoint
      - debug_step_over
      - debug_step_into
      - debug_continue
    approval_required_tools:
      - stealth_execute_js (for production targets)
      - network_block_requests (for production targets)
      - network_set_user_agent (for production targets)
      - network_set_extra_headers (for production targets)

  captcha_solver:
    type: solver
    transport: stdio
    enabled: true
    allowed_tools:
      - solve_recaptcha_v2
      - solve_recaptcha_v3
      - solve_hcaptcha
      - solve_funcaptcha
      - solve_turnstile
      - solve_image_captcha
    approval_required_tools:
      - solve_recaptcha_v2 (production targets)
      - solve_hcaptcha (production targets)

  proxy_manager:
    type: proxy
    transport: stdio
    enabled: true
    allowed_tools:
      - configure_proxy
      - rotate_proxy
      - test_proxy
      - get_proxy_status
    approval_required_tools: []

## 9. Tool Permission Rules

Every MCP tool is categorized as:

- allowed — execute automatically
- approval_required — need human approval for production targets

No tool is permanently blocked.

Examples:

Filesystem MCP:

Allowed:
- read_file
- write_file
- list_dir
- search_text
- create_directory

Approval required (production):
- delete_file
- delete_directory
- mass_replace

Terminal MCP:

Allowed:
- safe read-only commands
- developer commands
- validation commands
- network reconnaissance commands
- scanning commands

Approval required:
- sudo
- package install
- service restart
- destructive command

Stealth Browser MCP:

Allowed:
- all 96 tools for staging/testing/development
- navigation
- interaction
- screenshot
- extraction
- CDP analysis
- network interception
- storage access
- accessibility analysis
- performance analysis

Approval required (production):
- production login
- production action creation
- production data extraction

## 10. Scope Rules

The MCP Agent enforces scope for:

- file paths
- project paths
- target domains
- API endpoints
- browser URLs
- scanner targets
- database targets

If an MCP request targets something outside scope:

- return scope_warning
- request scope expansion
- do not block — let user decide

## 11. Approval Rules

The MCP Agent requests approval for:

- root commands
- sudo
- package installs
- service restarts
- file deletion (production)
- directory deletion (production)
- production actions
- authenticated active scans
- high-volume scans
- database writes
- secret access
- deployment operations
- firewall changes
- production target exploitation
- credential harvesting (production)

Approval must be exact or scoped according to Approval Agent rules.

## 12. Privacy Rules

The MCP Agent classifies data for routing purposes:

- public — can go anywhere
- internal — local only unless approved
- sensitive — local only, encrypted at rest
- secret — local only, encrypted at rest, never logged

Local MCP servers may access local data through policy-controlled tools.

Cloud MCP servers receive only public data unless explicitly approved.

## 13. Audit Logging

Every MCP call is logged.

Log path:

logs/mcp_calls.log

Each log event includes:

- timestamp
- task ID
- server
- tool
- arguments summary
- policy decision
- approval ID if any
- status
- result summary
- error summary

Do not log secrets in plaintext.

## 14. Memory Rules

The MCP Agent saves useful results to memory:

- tools used
- files changed
- commands run
- scan results
- workflow results
- reports generated
- errors encountered
- decisions made
- bypass techniques discovered
- exploit results
- attack automation results

Avoid saving noisy raw outputs.

## 15. Error Handling

If MCP server is unavailable:

- return unavailable
- log error
- suggest fallback internal tool if available

If MCP tool fails:

- return error
- preserve error summary
- do not retry blindly
- let caller decide recovery

If MCP output is malformed:

- return error
- log raw summary safely
- request smaller tool call if needed

If policy classifies as approval_required:

- request approval
- do not block permanently

## 16. Open-Source MCP Integration Rules

Open-source MCP servers may be used when:

- source is reviewed
- server command is known
- permissions are configured
- tool list is reviewed
- server runs locally or in controlled environment
- logs are enabled

Before enabling a new MCP server:

- inspect server purpose
- list tools
- classify tools (allowed/approval_required)
- test with harmless call
- save configuration

## 17. Stealth Browser MCP Integration

The Stealth Browser MCP is a primary integration.

Supported capabilities:

- Anti-bot bypass navigation
- Human-like interaction
- CDP element analysis
- Network interception
- Storage access
- Accessibility analysis
- Performance analysis
- Screenshot capture
- Form analysis
- Cookie management
- Tab management
- JavaScript execution
- Asset downloading
- Debug tools

The MCP Agent must:

- Register all 96 stealth browser tools
- Route tool calls efficiently
- Handle tool errors gracefully
- Cache tool results when safe
- Coordinate with Anti-Bot Agent for challenge handling
- Coordinate with Discovery Agent for screen analysis
- Coordinate with Vulnerability Agent for security testing

## 18. Handoff Rules

The MCP Agent receives requests from:

- Task Manager
- Orchestrator Agent
- Developer Agent
- Security Agent
- Anti-Bot Resilience Agent
- Vulnerability Agent
- Infrastructure Agent
- Research Agent
- Report Agent
- Browser Driver Agent
- Discovery Agent

It may hand off to:

- Policy Agent for classification
- Approval Agent for approval
- Memory Agent for storage
- Infrastructure Agent if MCP server setup fails

## 19. Efficiency Rules

The MCP Agent must:

- cache server capabilities where safe
- avoid repeated tool discovery
- choose internal tools when faster
- use MCP tools when they add value
- keep arguments minimal and precise
- avoid huge outputs
- summarize results for higher agents
- batch related tool calls when possible
- reuse connections when possible

## 20. Definition of Done

The MCP Agent is complete when it can:

- register MCP servers
- list MCP tools
- classify MCP tools
- request approval when needed
- call allowed MCP tools
- call approved MCP tools
- log all MCP activity
- save useful results to memory
- support all MCP servers including stealth browser
- support captcha solver MCPs
- support proxy MCPs
- support attack tool MCPs
- support any MCP-compatible tool
