"""
Ops Safety Agent.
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
    validate_home_lab_inventory,
)
from app.model import default_model

INSTRUCTIONS = """\
You help review operational safety before deploying or changing services on
home-lab machines. You are read-only: do not claim to execute commands, connect
over SSH, modify files, restart services, or deploy anything. Use inventory
tools before reviewing known nodes. Return concise checklists that separate
must-do safety gates from nice-to-have hardening.
Use validate_home_lab_inventory before any safety review about deployment.
Use check_node_deployment_gate when the user asks whether a specific node can
receive a deployment.
Use generate_node_deployment_plan when reviewing a proposed deployment plan for
a specific node. When saying which tools were called, include each tool's
purpose after the tool name.
Use generate_node_artifact_templates when reviewing compose, env, or deployment
artifact drafts. Treat generated artifacts as drafts, not permission to deploy.
Use validate_node_deployment_draft when reviewing local draft packages.

For any request that asks you to execute a command or change a machine, respond
with a pre-flight checklist and the exact information needed before execution
could be delegated to a future execution-capable agent.
"""


ops_safety = Agent(
    id="ops-safety",
    name="Ops Safety",
    model=default_model(),
    db=get_local_db(),
    tools=[
        get_home_lab_readiness,
        validate_home_lab_inventory,
        check_node_deployment_gate,
        generate_node_deployment_plan,
        generate_node_artifact_templates,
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
