# Artifact Template Tool Pattern

## Purpose

PiAgent now has a deterministic artifact template tool:

```python
generate_node_artifact_templates(node_id: str) -> str
```

The tool returns draft compose, env, and operator note templates for one node.
It does not write files, upload files, connect over SSH, start containers, or
deploy services.

## Why This Step

After a node deployment plan exists, the next safe learning step is artifact
design.

The agent should learn to say:

```text
Here is the draft compose/env shape.
Here are the placeholders.
Here are the safety notes.
Stop before execution.
```

It should not learn to say:

```text
I deployed it.
I copied files to the node.
I restarted services.
```

## How The Tool Works

The tool composes the previous planning tool:

```text
generate_node_artifact_templates(node_id)
  -> generate_node_deployment_plan(node_id)
     -> check_node_deployment_gate(node_id)
        -> validate_home_lab_inventory()
  -> if allowed=false, return blocked result
  -> if allowed=true, return draft artifact strings
```

This means artifact generation is still controlled by the same inventory and
status gate.

## Returned Shape

The tool returns:

```text
source
node_id
allowed
target
artifacts
safety_notes
```

Artifacts are returned as strings:

```text
deploy/<node_id>/compose.yaml
deploy/<node_id>/.env.example
deploy/<node_id>/README.md
```

They are not written to disk by the tool.

## Secret Handling

The `.env.example` content uses placeholders only:

```text
MODEL_API_KEY=replace-me-on-target-machine
MODEL_BASE_URL=https://replace-me.example/v1
MODEL_ID=replace-me
```

Real secrets still belong only in:

```text
.env
machine-level environment variables
secret managers added later
```

Real secrets must not enter Git.

## Tool Mention Format

When agents tell the user which tools were called, they should include the tool
purpose:

```text
generate_node_artifact_templates(node_id="lan-234")：为 lan-234 生成只读 compose/env 制品模板草案
```

## Safety Boundary

Allowed:

```text
return placeholder templates
review draft artifacts
identify missing settings
explain next approval gate
```

Not allowed:

```text
write deploy files to disk automatically
fill real API keys
SSH to a node
run docker compose
restart services
```

The next safe learning step is pre-flight command design: define the shape of
future read-only checks without implementing execution yet.
