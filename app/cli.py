"""
Command-line entrypoint for PiAgent.
"""

from app.config import get_runtime_settings
from app.main import agent_os


def main() -> None:
    """Serve the local AgentOS app."""
    runtime = get_runtime_settings()
    agent_os.serve(app="app.main:app", host=runtime.host, port=runtime.port, reload=False)
