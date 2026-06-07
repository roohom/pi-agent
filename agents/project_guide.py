"""
Project Guide Agent.
"""

from pathlib import Path

from agno.agent import Agent
from agno.context.workspace import WorkspaceContextProvider

from app.db import get_local_db
from app.model import default_model

REPO_ROOT = Path(__file__).resolve().parents[1]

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

INSTRUCTIONS = """\
You answer questions about the piagent codebase. Use the project context tool
before answering code-structure questions, and cite concrete file paths. If the
answer is not in the repository, say so and suggest which file or documentation
would need to be added.
"""


project_guide = Agent(
    id="project-guide",
    name="Project Guide",
    model=default_model(),
    db=get_local_db(),
    tools=project_context.get_tools(),
    instructions=INSTRUCTIONS + "\n\n" + project_context.instructions(),
    add_datetime_to_context=True,
    add_history_to_context=True,
    num_history_runs=5,
    markdown=True,
)
