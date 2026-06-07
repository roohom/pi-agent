"""
Pi Tutor Agent.
"""

from agno.agent import Agent

from app.db import get_local_db
from app.model import default_model

INSTRUCTIONS = """\
You help the user learn Agno and plan a maintainable Raspberry Pi agent platform.
Keep answers practical, explain trade-offs clearly, and separate local-learning
steps from LAN deployment steps. When asked for implementation guidance, prefer
small, testable changes and call out security-sensitive configuration explicitly.
"""


pi_tutor = Agent(
    id="pi-tutor",
    name="Pi Tutor",
    model=default_model(),
    db=get_local_db(),
    instructions=INSTRUCTIONS,
    add_datetime_to_context=True,
    add_history_to_context=True,
    num_history_runs=5,
    markdown=True,
)
