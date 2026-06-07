# Direct Tools Pattern

Direct tools are the simplest way to give an Agno agent concrete capabilities.

In this project, `home-lab-inventory` uses ordinary Python functions as tools:

```python
tools=[
    get_home_lab_inventory,
    get_home_lab_readiness,
    get_home_lab_node,
    list_home_lab_nodes_by_role,
]
```

Those functions live in:

```text
app/home_lab_inventory.py
```

The agent lives in:

```text
agents/home_lab_inventory.py
```

## How It Differs From Context Provider

Direct tools expose specific functions to the agent:

```text
get_home_lab_inventory()
get_home_lab_readiness()
get_home_lab_node(node_id)
list_home_lab_nodes_by_role(role)
```

The agent decides when to call them.

Context provider exposes a broader query entrypoint:

```text
query_piagent_codebase(question)
```

Behind that entrypoint, Agno can run a hidden sub-agent that uses lower-level tools.

## Rule Of Thumb

Use direct tools when the capability is small and explicit:

```text
read an inventory file
calculate readiness
fetch one API resource
run a narrow query
```

Use a context provider when the capability is a broader information source:

```text
search a codebase
query a document folder
inspect a knowledge base
summarize logs
```

## Reusing Tools Across Agents

The same Python tool can be shared by multiple agents.

For example, `home-lab-inventory` is focused on reading and explaining inventory data, while `home-lab-planner` is focused on deployment planning. The planner still benefits from the same inventory tools:

```python
tools=[get_home_lab_readiness, get_home_lab_node, list_home_lab_nodes_by_role]
```

This keeps inventory loading logic in one place:

```text
app/home_lab_inventory.py
```

The agents differ by instructions and purpose, not by duplicated data-access code.

## Security Note

The committed file is only an example:

```text
config/home_lab.example.json
```

Real LAN hostnames, IPs, or operational notes should go in:

```text
config/home_lab.local.json
```

That local file is ignored by Git.
