# Node Status And Deployment Gates

## Node Status Model

PiAgent uses node status to decide what kind of action is allowed for a machine.

```text
planned -> ready -> deployed -> disabled
```

These are node lifecycle states, not service health states.

## Status Meanings

`planned` means the node exists in inventory but has not been verified.

Allowed:

```text
planning
checklist generation
safety review
```

Not allowed:

```text
deployment
service restart
file changes
shell execution
```

`ready` means the node has passed pre-flight checks and can be considered a deployment target.

Allowed:

```text
deployment planning
compose/env generation
future narrow execution after approval
```

`deployed` means services are already running on the node.

Allowed:

```text
health checks
log inspection
upgrade planning
backup review
```

`disabled` means the node is intentionally excluded from automation.

Allowed:

```text
read-only explanation
```

Not allowed:

```text
deployment
maintenance execution
target selection
```

## Deployment Gate Tool

The deterministic deployment gate lives in:

```text
app/home_lab_inventory.py
```

Tool:

```python
check_node_deployment_gate(node_id: str) -> str
```

It returns structured JSON:

```text
allowed
required_status
current_status
blockers
warnings
next_allowed_actions
```

## Why This Matters

Without a gate, an agent may produce a deployment plan for a node that is still only planned.

With a gate:

```text
user asks to deploy to lan-234
  -> agent calls check_node_deployment_gate("lan-234")
  -> tool returns allowed=false with blockers
  -> agent explains what must happen first
```

This turns safety policy into code.

## Design Rule

Use status gates before any future execution tool.

The future execution path should look like:

```text
read inventory
validate inventory
check node gate
get user approval
run narrow execution tool
verify result
record outcome
```

PiAgent is currently implementing the first three steps.
