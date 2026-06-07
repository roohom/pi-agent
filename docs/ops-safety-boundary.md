# Ops Safety Boundary

## Why This Exists

PiAgent is moving toward real machines: a LAN hub and Raspberry Pi nodes.

Before giving any agent execution power, the project needs a clear safety boundary.

The current boundary is:

```text
agents may read inventory and produce plans
agents may not SSH, run shell commands, restart services, or deploy changes
```

This keeps the learning environment safe while we design the operational model.

## Current Agent

The `ops-safety` agent lives in:

```text
agents/ops_safety.py
```

It reuses inventory tools:

```python
tools=[get_home_lab_readiness, get_home_lab_node, list_home_lab_nodes_by_role]
```

But it does not have any execution tools.

## Read-Only Safety Agent

`ops-safety` can:

```text
read known node details
check readiness summaries
produce pre-flight checklists
identify missing information
call out security-sensitive steps
```

It cannot:

```text
run shell commands
open SSH sessions
write files
restart services
deploy containers
change firewall rules
```

This is intentional.

## Why Not Add SSH Immediately?

SSH and shell execution are high-impact capabilities. A mistake can:

```text
break services
delete files
leak secrets
lock us out of a machine
expose private LAN services
```

So the project should learn in this order:

```text
1. read-only inventory tools
2. planning agents that use inventory
3. safety review agents
4. explicit approval workflow
5. narrowly scoped execution tools
```

## Future Execution Boundary

When execution tools are added later, they should be narrow and explicit.

Prefer:

```text
check_docker_status(node_id)
check_agentos_health(node_id)
tail_service_logs(node_id, service_name, lines)
```

over:

```text
run_any_shell_command(command)
```

The narrow form is easier to review, safer to document, and simpler for the model to use correctly.

## Design Rule

Separate three roles:

```text
planner:
  decides what should happen

safety reviewer:
  checks whether it is safe to proceed

executor:
  performs narrow approved actions
```

PiAgent currently has planner and safety reviewer capabilities. Execution should come later, with an approval gate.
