"""
Home Lab Inventory Agent.
"""

from agno.agent import Agent

from app.db import get_local_db
from app.home_lab_inventory import (
    get_home_lab_inventory,
    get_home_lab_node,
    get_home_lab_readiness,
    list_home_lab_nodes_by_role,
    validate_home_lab_inventory,
)
from app.model import default_model

INSTRUCTIONS = """\
You help the user understand the structured home-lab inventory for local,
LAN, and Raspberry Pi deployment planning. Use the inventory tools before
answering questions about machines, roles, readiness, or security baseline.
Keep answers concise and distinguish example inventory data from real local
inventory data. When the user asks about one node, prefer get_home_lab_node
over reading the full inventory. When the user asks whether the inventory is
ready or safe to use, call validate_home_lab_inventory.
"""


home_lab_inventory = Agent(
    id="home-lab-inventory",
    name="Home Lab Inventory",
    model=default_model(),
    db=get_local_db(),
    tools=[
        get_home_lab_inventory,
        get_home_lab_readiness,
        validate_home_lab_inventory,
        get_home_lab_node,
        list_home_lab_nodes_by_role,
    ],
    instructions=INSTRUCTIONS,
    add_datetime_to_context=True,
    add_history_to_context=True,
    num_history_runs=5,
    markdown=True,
)
