# Context Provider Pattern

## What It Means

In Agno, a context provider wraps a context source into tools an agent can use.

In this project, `WorkspaceContextProvider` wraps the local `piagent` codebase into a query entrypoint:

```text
query_piagent_codebase(question)
```

The outer agent does not need to know how to list files, search code, read files, or summarize findings. It asks the context provider a question, receives a grounded answer, and then responds to the user.

## How It Works Here

The implementation lives in:

```text
agents/project_guide.py
```

The important part is:

```python
project_context = WorkspaceContextProvider(
    id="piagent-codebase",
    name="PiAgent Codebase",
    root=REPO_ROOT,
    model=default_model(),
    exclude_patterns=[
        ".env",
        ".venv/**",
        ".git/**",
        ".idea/**",
        "__pycache__/**",
        "tmp/**",
        "*.egg-info/**",
    ],
)
```

Then the provider is attached to the agent:

```python
project_guide = Agent(
    id="project-guide",
    name="Project Guide",
    model=default_model(),
    db=get_local_db(),
    tools=project_context.get_tools(),
    instructions=INSTRUCTIONS + "\n\n" + project_context.instructions(),
    ...
)
```

This creates the following flow:

```text
User
  -> Project Guide agent
  -> query_piagent_codebase(question)
  -> WorkspaceContextProvider
  -> hidden workspace sub-agent
  -> read-only workspace tools: list/search/read
  -> grounded result
  -> Project Guide final answer
```

## Is It LLM-Driven Or Hard-Coded?

It is both.

The hard-coded part is the low-level workspace capability:

```text
list files
search content
read files
respect exclude patterns
```

The LLM-driven part is the hidden sub-agent. In Agno's default mode, `WorkspaceContextProvider` builds an internal `Agent` that decides which workspace tools to call and how to summarize the result.

That is why it feels like:

```text
main agent -> calls a specialist sub-agent -> gets context -> answers user
```

## Who Creates `query_piagent_codebase`?

Agno creates it automatically from the provider `id`.

This project uses:

```python
WorkspaceContextProvider(id="piagent-codebase", ...)
```

Agno sanitizes the id and prefixes it with `query_`:

```text
piagent-codebase -> piagent_codebase -> query_piagent_codebase
```

Different ids create different query tools:

```text
id="docs"          -> query_docs
id="home-network"  -> query_home_network
id="deploy-notes"  -> query_deploy_notes
```

## Default Mode Vs Tools Mode

By default, the outer agent receives one high-level query tool:

```text
query_piagent_codebase(question)
```

The hidden sub-agent handles file listing, searching, reading, and summarizing.

Agno also supports exposing the raw workspace tools directly with `ContextMode.tools`. In that mode, the outer agent sees lower-level tools such as:

```text
list_files
search_content
read_file
```

The trade-off:

```text
default mode:
  simpler for the outer agent
  hides file-search orchestration behind one query tool

tools mode:
  more control for the outer agent
  more tool decisions exposed to the outer agent
```

For PiAgent, default mode is the better learning step because it is easier to reason about:

```text
Project Guide talks to a codebase specialist.
```

## Design Pattern Analogy

This is closest to:

```text
Facade + Adapter + a hidden specialist agent
```

It is like a facade because it turns a complex subsystem into one simple entrypoint:

```text
codebase search/read/summarize -> query_piagent_codebase(question)
```

It is like an adapter because it turns a local workspace into an agent-callable tool.

It is not mainly a factory pattern. Objects are created, but creation is not the core idea.

It is not mainly a strategy pattern. The point is not swapping algorithms for one behavior; the point is giving an agent access to a grounded context source.

## Why This Matters

This pattern lets an agent answer from real context instead of only model memory.

For PiAgent, that means future agents can get grounded access to:

```text
project code
deployment notes
Raspberry Pi inventory
LAN topology docs
runbooks
logs
database schemas
```

Each context source can become a focused query entrypoint. The outer agent stays clean, while the messy details of retrieving and summarizing context stay behind a provider boundary.
