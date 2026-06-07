"""
AgentOS application.
"""

from pathlib import Path
from typing import Any

from agno.os import AgentOS
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import get_runtime_settings
from app.db import get_local_db


def _load_agents() -> list[Any]:
    runtime = get_runtime_settings()
    if runtime.agent_mode == "pi-local":
        from agents.pi_local_ops import pi_local_ops

        return [pi_local_ops]

    from agents.home_lab_inventory import home_lab_inventory
    from agents.home_lab_planner import home_lab_planner
    from agents.ops_safety import ops_safety
    from agents.pi_local_ops import pi_local_ops
    from agents.pi_tutor import pi_tutor
    from agents.project_guide import project_guide

    return [pi_tutor, pi_local_ops, home_lab_planner, project_guide, home_lab_inventory, ops_safety]


agent_os = AgentOS(
    name="PiAgent",
    agents=_load_agents(),
    db=get_local_db(),
    tracing=True,
    config=str(Path(__file__).parent / "config.yaml"),
)

app = agent_os.get_app()

WEB_DIR = Path(__file__).resolve().parent.parent / "web"
if WEB_DIR.exists():
    app.mount("/ui-static", StaticFiles(directory=WEB_DIR), name="piagent-ui-static")


    @app.api_route("/ui", methods=["GET", "HEAD"], include_in_schema=False)
    @app.api_route("/ui/", methods=["GET", "HEAD"], include_in_schema=False)
    async def get_piagent_ui() -> FileResponse:
        return FileResponse(WEB_DIR / "index.html")
