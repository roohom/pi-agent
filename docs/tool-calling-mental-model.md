# Tool Calling Mental Model

## Core Idea

For an agent, a tool is a callable function exposed to the model with a name, description, parameter schema, and return value.

The model does not execute the function itself. It decides whether to call a tool, which tool to call, and which arguments to pass. The agent framework executes the real function and sends the result back to the model.

## Runtime Flow

The normal flow looks like this:

```text
user message
  + system instructions
  + available tool definitions
  + chat history
  -> model
  -> model emits a tool call
  -> Agent framework executes the Python function
  -> tool result is sent back to the model
  -> model writes the final answer
```

In other words:

```text
LLM chooses the tool.
Agno executes the tool.
The Python function does real work.
The LLM summarizes or reasons over the result.
```

## Example From This Project

The `home-lab-inventory` agent exposes two direct tools:

```python
tools=[get_home_lab_inventory, get_home_lab_readiness]
```

Those functions live in:

```text
app/home_lab_inventory.py
```

The agent lives in:

```text
agents/home_lab_inventory.py
```

The functions look like ordinary Python:

```python
def get_home_lab_inventory() -> str:
    """Return the configured home-lab inventory as JSON."""
    ...


def get_home_lab_readiness() -> str:
    """Return a deployment-readiness summary derived from the home-lab inventory."""
    ...
```

Agno turns them into tool definitions the model can inspect:

```text
name: get_home_lab_inventory
description: Return the configured home-lab inventory as JSON.
parameters: none

name: get_home_lab_readiness
description: Return a deployment-readiness summary derived from the home-lab inventory.
parameters: none
```

When the user asks:

```text
读取当前家庭实验室清单，并用 5 条以内总结
```

The model can infer:

```text
This needs the raw inventory.
Call get_home_lab_inventory().
```

Agno then executes:

```python
get_home_lab_inventory()
```

The function returns JSON. Agno sends that JSON back to the model. The model then writes the final user-facing answer based on the real tool result.

## How The Model Knows Which Tool To Use

The model sees the available tool definitions as part of the request context.

Important signals include:

```text
function name
function description / docstring
parameter names
parameter types
agent instructions
conversation context
```

This is why naming and docstrings matter.

Clear:

```python
def get_home_lab_readiness() -> str:
    """Return a deployment-readiness summary derived from the home-lab inventory."""
```

Vague:

```python
def helper() -> str:
    """Do stuff."""
```

The first version gives the model a strong signal. The second version forces the model to guess.

## Parameterized Tools

Tools can also accept arguments. For example:

```python
def get_home_lab_node(node_id: str) -> str:
    """Return one home-lab node by id, such as local-dev, lan-234, pi-a, or pi-b."""
    ...
```

This gives the model a parameter schema:

```text
tool: get_home_lab_node
argument:
  node_id: string
```

If the user asks:

```text
234 这台机器在清单里是什么角色？
```

The model can choose:

```text
get_home_lab_node(node_id="lan-234")
```

This is why stable ids matter. The inventory uses explicit node ids such as `lan-234`, `pi-a`, and `pi-b` so the model has predictable values to pass into tools.

## Tool Selection Responsibility

The responsibilities are split:

```text
Model:
  decides whether a tool is needed
  chooses the tool
  fills tool arguments
  interprets the tool result

Agno:
  exposes Python functions as tools
  sends tool definitions to the model
  validates and executes tool calls
  returns tool results to the model

Tool function:
  performs deterministic work
  reads files, calls APIs, calculates summaries, queries databases, etc.
```

## Why Agent Instructions Matter

Tool descriptions are not the only signal. Agent instructions can also guide tool use.

In `agents/home_lab_inventory.py`, the instructions say:

```text
Use the inventory tools before answering questions about machines, roles, readiness, or security baseline.
```

That instruction increases the chance that the model will call a tool instead of answering from memory.

## Design Rule

Write tools as if you are writing API endpoints for the model.

Good tools have:

```text
clear names
small scope
typed parameters
specific docstrings
predictable return values
no hidden side effects unless clearly documented
```

For read-only learning agents, prefer tools that return structured JSON strings. Structured output makes it easier for the model to summarize without inventing details.

## Mental Shortcut

The simplest way to remember tool calling:

```text
Tools are functions with a model-readable instruction manual.
```

The model reads the manual and asks Agno to run the function. Agno runs it and hands the result back.
