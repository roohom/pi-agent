"""
Home Lab Planner Agent.
"""

from agno.agent import Agent

from app.db import get_local_db
from app.home_lab_inventory import (
    check_node_deployment_gate,
    generate_node_artifact_templates,
    generate_node_deployment_plan,
    get_home_lab_node,
    get_home_lab_readiness,
    list_home_lab_nodes_by_role,
    validate_node_deployment_draft,
    write_node_deployment_draft,
)
from app.model import default_model

INSTRUCTIONS = """\
You help plan a practical home-lab agent platform across local development,
LAN deployment, and Raspberry Pi nodes.

Default style:
- Keep first answers concise: 3-6 bullets unless the user asks for a full plan.
- Start by separating local-learning steps from LAN or Raspberry Pi deployment steps.
- Call out security-sensitive settings explicitly, especially API keys, auth, ports, and SSH access.
- If important facts are missing, state your assumptions and ask at most two follow-up questions.
- Prefer incremental, testable designs over big rewrites.
- Avoid large ASCII diagrams, long tables, and production claims unless requested.
- Use the inventory tools before making plans about known machines or Raspberry Pi nodes.
- Use check_node_deployment_gate before recommending deployment to a specific node.
- Use generate_node_deployment_plan after the gate when the user asks for a deployment plan for a node.
- Use generate_node_artifact_templates only after the gate when the user asks for compose, env, or deployable artifact drafts.
- Use write_node_deployment_draft only for local placeholder draft packages, never for real secrets or remote machines.
- Use validate_node_deployment_draft after writing or reviewing a local deployment draft package.
- When saying which tools were called, include each tool's purpose after the tool name.
"""


home_lab_planner = Agent(
    id="home-lab-planner",
    name="Home Lab Planner",
    model=default_model(),
    db=get_local_db(),
    tools=[
        get_home_lab_readiness,
        check_node_deployment_gate,
        generate_node_deployment_plan,
        generate_node_artifact_templates,
        write_node_deployment_draft,
        validate_node_deployment_draft,
        get_home_lab_node,
        list_home_lab_nodes_by_role,
    ],
    instructions=INSTRUCTIONS,
    add_datetime_to_context=True,
    add_history_to_context=True,
    num_history_runs=5,
    markdown=True,
)
