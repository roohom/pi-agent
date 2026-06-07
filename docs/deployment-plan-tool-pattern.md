# Deployment Plan Tool Pattern

## Purpose

PiAgent now has a deterministic planning tool:

```python
generate_node_deployment_plan(node_id: str) -> str
```

The tool creates a read-only deployment plan skeleton for one node. It does not
connect to the node, write files, run SSH, start containers, or deploy services.

## Why This Step

The learning path is:

```text
local Agno practice
  -> LAN hub planning
  -> Raspberry Pi workers
  -> future narrow execution tools
```

Before adding execution, the agent should learn to produce plans from real
inventory data and safety gates instead of improvising from memory.

## How The Tool Works

The tool composes existing inventory tools:

```text
generate_node_deployment_plan(node_id)
  -> check_node_deployment_gate(node_id)
     -> validate_home_lab_inventory()
  -> read node inventory
  -> return structured plan JSON
```

If the gate is blocked, the plan is blocked too. This keeps `planned` and
`disabled` nodes from accidentally receiving deployment instructions.

## Returned Shape

The tool returns:

```text
source
node_id
allowed
gate
target
plan_steps
blocked_plan_note
```

When `allowed` is `true`, `plan_steps` contains phases:

```text
inventory
preflight
artifact-design
approval-boundary
```

When `allowed` is `false`, `plan_steps` is empty and the result keeps the gate
blockers visible.

## Agent Roles

`home-lab-planner` uses the plan tool to generate structured deployment plans.

`ops-safety` uses the same tool to review whether a proposed plan respects the
safety boundary.

This reinforces the project rule:

```text
tool = reusable capability
agent = role-specific orchestrator
```

## Tool Mention Format

When agents tell the user which tools were called, they should include what each
tool does:

```text
validate_home_lab_inventory()：校验清单是否满足安全规划要求
check_node_deployment_gate(node_id="lan-234")：判断 lan-234 当前是否允许部署
generate_node_deployment_plan(node_id="lan-234")：为 lan-234 生成只读部署计划草案
```

## Safety Boundary

This pattern still belongs to the read-only phase.

Allowed:

```text
read inventory
validate inventory
check gate
generate plan skeleton
review blockers
```

Not allowed:

```text
SSH
shell execution
file upload
container start/stop
service restart
deployment
```

The next safe learning step is implemented in
[`artifact-template-tool-pattern.md`](artifact-template-tool-pattern.md):
compose templates and env templates with placeholders only.
