# Reusable Tools And Agent Roles

## Core Idea

Tools can be reused by multiple agents.

But the deeper design idea is:

```text
tool = reusable capability
agent = role-specific orchestration
```

In PiAgent, the same inventory tools can support different agents:

```text
home-lab-inventory:
  explains what is in the inventory

home-lab-planner:
  uses the inventory to plan deployment steps
```

The tools are shared. The agent roles are different.

## Current Example

The inventory functions live in:

```text
app/home_lab_inventory.py
```

They include:

```python
get_home_lab_inventory()
get_home_lab_readiness()
get_home_lab_node(node_id)
list_home_lab_nodes_by_role(role)
```

The inventory-focused agent uses them here:

```text
agents/home_lab_inventory.py
```

The planning-focused agent reuses some of them here:

```text
agents/home_lab_planner.py
```

This means both agents use the same source of truth for inventory data.

## Capability Layer Vs Orchestration Layer

This project is starting to separate two layers:

```text
app/
  capability layer
  deterministic Python logic
  reads data, validates inputs, calculates summaries

agents/
  orchestration layer
  agent roles and instructions
  decides when to use capabilities and how to explain results
```

For example:

```text
app/home_lab_inventory.py
  knows how to read and summarize inventory data

agents/home_lab_inventory.py
  explains inventory to the user

agents/home_lab_planner.py
  uses inventory data to plan deployment steps
```

This separation keeps the code easier to maintain.

## Single Source Of Truth

Inventory loading logic should not be copied into every agent.

If the inventory schema changes later, only this module should need to change:

```text
app/home_lab_inventory.py
```

Agents should reuse the capability instead of reimplementing it.

That gives the project one place for:

```text
where inventory files live
how local inventory overrides example inventory
how node ids are looked up
how readiness is calculated
how errors are shaped
```

## Same Tools, Different Behavior

Two agents can use the same tools but behave differently because their instructions are different.

```text
Home Lab Inventory agent:
  "Tell me what the inventory says."

Home Lab Planner agent:
  "Use the inventory to decide the next deployment step."
```

That gives us a useful formula:

```text
shared tools + different instructions = different agent roles
```

This is a powerful pattern for building a maintainable agent platform.

## Why This Matters For Production

As PiAgent grows, more agents may need the same capabilities:

```text
ops-agent
security-agent
deployment-agent
monitor-agent
troubleshooting-agent
```

Many of them may need to know:

```text
which node is 234
which nodes are Raspberry Pi workers
which services are planned
which machines are ready
what security baseline applies
```

If those capabilities are well-designed tools, each new agent can compose them instead of duplicating implementation.

## Design Rule

Put deterministic, reusable capabilities in `app/`.

Put role-specific agent definitions in `agents/`.

Prefer:

```text
one reusable tool used by several agents
```

over:

```text
several agents each reimplementing the same logic
```

This keeps the project understandable for future maintainers and makes the agent layer feel like orchestration instead of tangled business logic.
