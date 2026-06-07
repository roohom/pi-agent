"""
Local database factory.
"""

from pathlib import Path

from agno.db.sqlite import SqliteDb

DATA_DIR = Path("tmp")
DATA_DIR.mkdir(exist_ok=True)


def get_local_db() -> SqliteDb:
    """Create the local SQLite database used by AgentOS and agents."""
    return SqliteDb(
        db_file=str(DATA_DIR / "piagent.db"),
        session_table="sessions",
        memory_table="user_memories",
        metrics_table="metrics",
        eval_table="eval_runs",
    )
