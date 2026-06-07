"""
Home-lab inventory helpers.
"""

import json
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
EXAMPLE_INVENTORY = REPO_ROOT / "config" / "home_lab.example.json"
LOCAL_INVENTORY = REPO_ROOT / "config" / "home_lab.local.json"
REQUIRED_NODE_FIELDS = {"id", "role", "hostname", "address", "os", "runtime", "planned_services", "status"}
VALID_NODE_STATUSES = {"planned", "ready", "deployed", "disabled"}
VALID_NODE_ROLES = {"development", "lan-hub", "edge-worker"}
DEPLOY_ROOT = REPO_ROOT / "deploy"


def _inventory_path() -> Path:
    return LOCAL_INVENTORY if LOCAL_INVENTORY.exists() else EXAMPLE_INVENTORY


def _load_inventory() -> dict[str, Any]:
    with _inventory_path().open(encoding="utf-8") as inventory_file:
        return json.load(inventory_file)


def get_home_lab_inventory() -> str:
    """Return the configured home-lab inventory as JSON."""
    inventory = _load_inventory()
    inventory["_source"] = str(_inventory_path().relative_to(REPO_ROOT))
    return json.dumps(inventory, ensure_ascii=False, indent=2)


def get_home_lab_readiness() -> str:
    """Return a deployment-readiness summary derived from the home-lab inventory."""
    inventory = _load_inventory()
    nodes = inventory.get("nodes", [])
    statuses: dict[str, int] = {}
    for node in nodes:
        status = node.get("status", "unknown")
        statuses[status] = statuses.get(status, 0) + 1

    missing = []
    required_roles = {"development", "lan-hub", "edge-worker"}
    present_roles = {node.get("role") for node in nodes}
    for role in sorted(required_roles - present_roles):
        missing.append(f"Missing node role: {role}")

    if not inventory.get("security_baseline"):
        missing.append("Missing security_baseline checklist.")

    readiness = {
        "source": str(_inventory_path().relative_to(REPO_ROOT)),
        "node_count": len(nodes),
        "status_counts": statuses,
        "roles": sorted(role for role in present_roles if role),
        "gaps": missing,
        "next_step": "Fill config/home_lab.local.json with real LAN details before planning deployment."
        if _inventory_path() == EXAMPLE_INVENTORY
        else "Use this inventory to plan the next deployment step.",
    }
    return json.dumps(readiness, ensure_ascii=False, indent=2)


def validate_home_lab_inventory() -> str:
    """Validate the home-lab inventory and return issues that block safe deployment planning."""
    inventory = _load_inventory()
    source = _inventory_path()
    nodes = inventory.get("nodes", [])
    issues: list[dict[str, Any]] = []
    warnings: list[dict[str, Any]] = []

    if source == EXAMPLE_INVENTORY:
        issues.append(
            {
                "code": "using-example-inventory",
                "message": "The active inventory is config/home_lab.example.json, not config/home_lab.local.json.",
                "fix": "Copy config/home_lab.example.json to config/home_lab.local.json and fill real local details.",
            }
        )

    if not isinstance(nodes, list) or not nodes:
        issues.append(
            {
                "code": "missing-nodes",
                "message": "Inventory must include at least one node.",
                "fix": "Add nodes for local development, the LAN hub, and Raspberry Pi workers.",
            }
        )
        nodes = []

    seen_ids = set()
    for index, node in enumerate(nodes):
        node_id = node.get("id", f"node[{index}]")
        missing_fields = sorted(REQUIRED_NODE_FIELDS - node.keys())
        if missing_fields:
            issues.append(
                {
                    "code": "missing-node-fields",
                    "node_id": node_id,
                    "fields": missing_fields,
                    "fix": "Fill all required node fields before using this node for planning.",
                }
            )

        if node.get("id") in seen_ids:
            issues.append(
                {
                    "code": "duplicate-node-id",
                    "node_id": node.get("id"),
                    "fix": "Node ids must be unique so tools can target the correct machine.",
                }
            )
        if node.get("id"):
            seen_ids.add(node["id"])

        status = node.get("status")
        if status and status not in VALID_NODE_STATUSES:
            warnings.append(
                {
                    "code": "unknown-node-status",
                    "node_id": node_id,
                    "status": status,
                    "known_statuses": sorted(VALID_NODE_STATUSES),
                }
            )

        role = node.get("role")
        if role and role not in VALID_NODE_ROLES:
            warnings.append(
                {
                    "code": "unknown-node-role",
                    "node_id": node_id,
                    "role": role,
                    "known_roles": sorted(VALID_NODE_ROLES),
                }
            )

        if node.get("role") in {"lan-hub", "edge-worker"} and node.get("status") != "ready":
            warnings.append(
                {
                    "code": "node-not-ready",
                    "node_id": node_id,
                    "status": node.get("status", "unknown"),
                    "message": "Deployment-target nodes should be marked ready only after OS, SSH, and runtime checks pass.",
                }
            )

    present_roles = {node.get("role") for node in nodes}
    missing_roles = sorted(VALID_NODE_ROLES - present_roles)
    if missing_roles:
        issues.append(
            {
                "code": "missing-required-roles",
                "roles": missing_roles,
                "fix": "Represent local development, LAN hub, and edge worker roles in the inventory.",
            }
        )

    if not inventory.get("security_baseline"):
        issues.append(
            {
                "code": "missing-security-baseline",
                "message": "Inventory must include a security_baseline checklist.",
                "fix": "Add security baseline items for secrets, auth, SSH, and Git hygiene.",
            }
        )

    result = {
        "source": str(source.relative_to(REPO_ROOT)),
        "valid": not issues,
        "issue_count": len(issues),
        "warning_count": len(warnings),
        "issues": issues,
        "warnings": warnings,
    }
    return json.dumps(result, ensure_ascii=False, indent=2)


def _find_node(inventory: dict[str, Any], node_id: str) -> dict[str, Any] | None:
    for node in inventory.get("nodes", []):
        if node.get("id") == node_id:
            return node
    return None


def check_node_deployment_gate(node_id: str) -> str:
    """Return whether a node is allowed to receive a new deployment."""
    inventory = _load_inventory()
    source = _inventory_path()
    node = _find_node(inventory, node_id)
    validation = json.loads(validate_home_lab_inventory())
    blockers = []
    warnings = []

    if node is None:
        known_ids = [known_node.get("id") for known_node in inventory.get("nodes", []) if known_node.get("id")]
        return json.dumps(
            {
                "source": str(source.relative_to(REPO_ROOT)),
                "node_id": node_id,
                "allowed": False,
                "operation": "deploy",
                "blockers": [f"Unknown node id: {node_id}"],
                "known_node_ids": known_ids,
                "next_allowed_actions": ["Choose a known node id from known_node_ids."],
            },
            ensure_ascii=False,
            indent=2,
        )

    status = node.get("status", "unknown")
    role = node.get("role", "unknown")

    if source == EXAMPLE_INVENTORY:
        blockers.append("Active inventory is still config/home_lab.example.json, not local real inventory.")

    for issue in validation.get("issues", []):
        if issue.get("code") != "using-example-inventory":
            blockers.append(issue.get("message") or issue.get("code"))

    if status != "ready":
        blockers.append(f"Node {node_id} must be ready before deployment; current status is {status}.")

    if status == "disabled":
        blockers.append(f"Node {node_id} is disabled and must not be selected for deployment.")

    if role not in {"lan-hub", "edge-worker"}:
        blockers.append(f"Node {node_id} has role {role}; only lan-hub or edge-worker nodes can receive deployments.")

    if node.get("runtime") != "docker-compose":
        warnings.append(f"Node {node_id} runtime is {node.get('runtime', 'unknown')}; deployment examples assume docker-compose.")

    for warning in validation.get("warnings", []):
        if warning.get("node_id") == node_id:
            warnings.append(warning.get("message") or warning.get("code"))

    next_allowed_actions = (
        [
            "Generate a deployment plan.",
            "Prepare compose and env templates.",
            "Run pre-flight checks before any future execution tool is used.",
        ]
        if not blockers
        else [
            "Fill config/home_lab.local.json with real machine details.",
            "Verify OS, SSH, network, Docker, ports, secrets, and rollback plan.",
            f"Mark {node_id} as ready only after checks pass.",
        ]
    )

    result = {
        "source": str(source.relative_to(REPO_ROOT)),
        "node_id": node_id,
        "operation": "deploy",
        "allowed": not blockers,
        "required_status": "ready",
        "current_status": status,
        "role": role,
        "blockers": blockers,
        "warnings": warnings,
        "next_allowed_actions": next_allowed_actions,
    }
    return json.dumps(result, ensure_ascii=False, indent=2)


def generate_node_deployment_plan(node_id: str) -> str:
    """Return a read-only deployment plan skeleton for one node after checking its deployment gate."""
    inventory = _load_inventory()
    source = _inventory_path()
    node = _find_node(inventory, node_id)
    gate = json.loads(check_node_deployment_gate(node_id))

    if node is None:
        return json.dumps(
            {
                "source": str(source.relative_to(REPO_ROOT)),
                "node_id": node_id,
                "allowed": False,
                "phase": "blocked",
                "blockers": gate.get("blockers", []),
                "known_node_ids": gate.get("known_node_ids", []),
                "next_actions": gate.get("next_allowed_actions", []),
            },
            ensure_ascii=False,
            indent=2,
        )

    services = node.get("planned_services", [])
    plan_steps = [
        {
            "phase": "inventory",
            "goal": "Confirm the target node identity, role, runtime, planned services, and active inventory source.",
            "checks": [
                f"Node id is {node_id}.",
                f"Role is {node.get('role', 'unknown')}.",
                f"Runtime is {node.get('runtime', 'unknown')}.",
                f"Planned services are: {', '.join(services) if services else 'none listed'}.",
            ],
        },
        {
            "phase": "preflight",
            "goal": "Verify the node can safely receive files and run services before any execution-capable tool exists.",
            "checks": [
                "OS version and architecture are known.",
                "SSH key login is available to the future operator.",
                "Docker or the declared runtime is installed.",
                "Required ports, disk space, and rollback path are documented.",
                "Secrets will come from .env or machine environment variables, not Git.",
            ],
        },
        {
            "phase": "artifact-design",
            "goal": "Prepare deployable artifacts without contacting the node.",
            "checks": [
                "Draft compose/service definitions for the planned services.",
                "Draft env templates with placeholder values only.",
                "Define persistent volume paths and backup expectations.",
                "Document how the service will be reached on the LAN.",
            ],
        },
        {
            "phase": "approval-boundary",
            "goal": "Stop before execution and require explicit human approval for any future machine-changing tool.",
            "checks": [
                "Review deployment gate output.",
                "Review generated artifacts.",
                "Confirm rollback plan.",
                "Only then delegate to a future narrowly scoped execution tool.",
            ],
        },
    ]

    result = {
        "source": str(source.relative_to(REPO_ROOT)),
        "node_id": node_id,
        "allowed": gate.get("allowed", False),
        "gate": gate,
        "target": {
            "hostname": node.get("hostname"),
            "address": node.get("address"),
            "role": node.get("role"),
            "status": node.get("status"),
            "runtime": node.get("runtime"),
            "planned_services": services,
        },
        "plan_steps": plan_steps if gate.get("allowed", False) else [],
        "blocked_plan_note": None
        if gate.get("allowed", False)
        else "Deployment plan generation stops at the gate until blockers are resolved.",
    }
    return json.dumps(result, ensure_ascii=False, indent=2)


def _agentos_service_block(node: dict[str, Any]) -> str:
    return f"""  agentos-api:
    image: piagent/agentos-api:local-draft
    restart: unless-stopped
    env_file:
      - .env
    environment:
      PIAGENT_NODE_ID: {node.get("id", "unknown")}
      PIAGENT_NODE_ROLE: {node.get("role", "unknown")}
      DATABASE_URL: postgresql://piagent:${{POSTGRES_PASSWORD}}@postgres:5432/piagent
    ports:
      - "8000:8000"
    volumes:
      - ./data/agentos:/app/data
    depends_on:
      - postgres
"""


def _postgres_service_block(_: dict[str, Any]) -> str:
    return """  postgres:
    image: postgres:16-alpine
    restart: unless-stopped
    environment:
      POSTGRES_DB: piagent
      POSTGRES_USER: piagent
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
    volumes:
      - postgres-data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U piagent -d piagent"]
      interval: 10s
      timeout: 5s
      retries: 5
"""


def _reverse_proxy_service_block(_: dict[str, Any]) -> str:
    return """  reverse-proxy:
    image: caddy:2-alpine
    restart: unless-stopped
    ports:
      - "8080:80"
    volumes:
      - ./Caddyfile:/etc/caddy/Caddyfile:ro
      - caddy-data:/data
      - caddy-config:/config
    depends_on:
      - agentos-api
"""


def _worker_agent_service_block(node: dict[str, Any]) -> str:
    return f"""  worker-agent:
    image: piagent/worker-agent:local-draft
    restart: unless-stopped
    env_file:
      - .env
    environment:
      PIAGENT_NODE_ID: {node.get("id", "unknown")}
      PIAGENT_NODE_ROLE: {node.get("role", "unknown")}
      PIAGENT_HUB_URL: ${{PIAGENT_HUB_URL}}
    volumes:
      - ./data/worker:/app/data
"""


def _placeholder_service_block(service: str) -> str:
    service_name = service.lower().replace(" ", "-")
    return f"""  {service_name}:
    image: TODO/{service_name}:latest
    restart: unless-stopped
    env_file:
      - .env
    volumes:
      - ./data/{service_name}:/data
"""


def _service_block(service: str, node: dict[str, Any]) -> str:
    service_templates = {
        "AgentOS": _agentos_service_block,
        "PostgreSQL": _postgres_service_block,
        "reverse-proxy": _reverse_proxy_service_block,
        "worker-agent": _worker_agent_service_block,
    }
    template = service_templates.get(service)
    return template(node) if template else _placeholder_service_block(service)


def _compose_template(node: dict[str, Any], services: list[str]) -> str:
    service_blocks = [_service_block(service, node) for service in services]
    if not service_blocks:
        service_blocks.append(_placeholder_service_block("placeholder-service"))

    volume_names = ["postgres-data", "caddy-data", "caddy-config"]
    volumes = "\n".join(f"  {volume_name}:" for volume_name in volume_names)

    return (
        "# Draft only. Review before use; do not commit real secrets.\n"
        "services:\n"
        f"{''.join(service_blocks)}"
        "\n"
        "volumes:\n"
        f"{volumes}\n"
        "\n"
        "networks:\n"
        "  default:\n"
        f"    name: piagent-{node.get('id', 'node')}\n"
    )


def _env_template(node: dict[str, Any]) -> str:
    return "\n".join(
        [
            "# Draft only. Fill on the target machine; do not commit real secrets.",
            "MODEL_PROVIDER=openai-compatible",
            "MODEL_API_KEY=replace-me-on-target-machine",
            "MODEL_BASE_URL=https://replace-me.example/v1",
            "MODEL_ID=replace-me",
            f"PIAGENT_NODE_ID={node.get('id', 'unknown')}",
            f"PIAGENT_NODE_ROLE={node.get('role', 'unknown')}",
            "PIAGENT_HUB_URL=http://192.168.1.234:8000",
            "AGENTOS_HOST=127.0.0.1",
            "AGENTOS_PORT=8000",
            "POSTGRES_PASSWORD=replace-me-on-target-machine",
            "",
        ]
    )


def _caddyfile_template() -> str:
    return "\n".join(
        [
            "# Draft only. Add authentication before exposing beyond trusted LAN.",
            ":80 {",
            "  reverse_proxy agentos-api:8000",
            "}",
            "",
        ]
    )


def _preflight_checklist(node: dict[str, Any]) -> str:
    return "\n".join(
        [
            f"# {node.get('id', 'unknown')} Preflight Checklist",
            "",
            "- Confirm this is the intended target host.",
            f"- Confirm address: {node.get('address', 'unknown')}.",
            f"- Confirm OS/runtime: {node.get('os', 'unknown')} / {node.get('runtime', 'unknown')}.",
            "- Confirm SSH key access manually before any future execution tool.",
            "- Confirm Docker Compose is installed if runtime is docker-compose.",
            "- Confirm ports are not already in use.",
            "- Confirm `.env` is created on the target machine with real secrets.",
            "- Confirm rollback path and backups.",
            "",
        ]
    )


def _rollback_notes(node: dict[str, Any]) -> str:
    return "\n".join(
        [
            f"# {node.get('id', 'unknown')} Rollback Notes",
            "",
            "- Keep the previous compose/env files before changing services.",
            "- Stop new services before restoring old files.",
            "- Restore database from backup if schema/data changes were applied.",
            "- Keep AgentOS unavailable to untrusted networks during rollback.",
            "",
        ]
    )


def generate_node_artifact_templates(node_id: str) -> str:
    """Return read-only compose and env template drafts for one gate-approved node."""
    inventory = _load_inventory()
    source = _inventory_path()
    node = _find_node(inventory, node_id)
    plan = json.loads(generate_node_deployment_plan(node_id))

    if node is None:
        return json.dumps(
            {
                "source": str(source.relative_to(REPO_ROOT)),
                "node_id": node_id,
                "allowed": False,
                "phase": "blocked",
                "blockers": plan.get("blockers", []),
                "known_node_ids": plan.get("known_node_ids", []),
            },
            ensure_ascii=False,
            indent=2,
        )

    if not plan.get("allowed", False):
        return json.dumps(
            {
                "source": str(source.relative_to(REPO_ROOT)),
                "node_id": node_id,
                "allowed": False,
                "phase": "blocked",
                "gate": plan.get("gate", {}),
                "blocked_artifact_note": "Artifact template generation stops at the deployment gate.",
            },
            ensure_ascii=False,
            indent=2,
        )

    services = node.get("planned_services", [])
    artifacts = [
        {
            "path": f"deploy/{node_id}/compose.yaml",
            "kind": "docker-compose",
            "content": _compose_template(node, services),
        },
        {
            "path": f"deploy/{node_id}/.env.example",
            "kind": "env-template",
            "content": _env_template(node),
        },
        {
            "path": f"deploy/{node_id}/Caddyfile.example",
            "kind": "reverse-proxy-template",
            "content": _caddyfile_template(),
        },
        {
            "path": f"deploy/{node_id}/preflight-checklist.md",
            "kind": "preflight-checklist",
            "content": _preflight_checklist(node),
        },
        {
            "path": f"deploy/{node_id}/rollback.md",
            "kind": "rollback-notes",
            "content": _rollback_notes(node),
        },
        {
            "path": f"deploy/{node_id}/README.md",
            "kind": "operator-notes",
            "content": "\n".join(
                [
                    f"# {node_id} Deployment Notes",
                    "",
                    "Draft only. Review inventory, gate output, secrets, ports, volumes, backups, and rollback before use.",
                    "",
                    "This artifact set is generated for planning. It is not a deployment command.",
                    "",
                ]
            ),
        },
    ]

    result = {
        "source": str(source.relative_to(REPO_ROOT)),
        "node_id": node_id,
        "allowed": True,
        "target": plan.get("target", {}),
        "artifacts": artifacts,
        "safety_notes": [
            "Templates contain placeholders only.",
            "Do not commit real .env files.",
            "Review image names, ports, volumes, and authentication before any execution step.",
            "Future execution must require explicit approval and a narrow tool.",
        ],
    }
    return json.dumps(result, ensure_ascii=False, indent=2)


def write_node_deployment_draft(node_id: str) -> str:
    """Write local deployment draft files for one gate-approved node."""
    templates = json.loads(generate_node_artifact_templates(node_id))
    if not templates.get("allowed", False):
        return json.dumps(
            {
                "node_id": node_id,
                "written": False,
                "reason": "Deployment draft writing stops at the deployment gate.",
                "templates": templates,
            },
            ensure_ascii=False,
            indent=2,
        )

    written_files = []
    for artifact in templates.get("artifacts", []):
        relative_path = Path(artifact["path"])
        if relative_path.is_absolute() or ".." in relative_path.parts:
            continue
        target_path = REPO_ROOT / relative_path
        target_path.parent.mkdir(parents=True, exist_ok=True)
        target_path.write_text(artifact["content"], encoding="utf-8")
        written_files.append(str(target_path.relative_to(REPO_ROOT)))

    return json.dumps(
        {
            "node_id": node_id,
            "written": True,
            "draft_dir": str((DEPLOY_ROOT / node_id).relative_to(REPO_ROOT)),
            "files": written_files,
            "next_step": "Review the draft package and run validate_node_deployment_draft before any execution step.",
        },
        ensure_ascii=False,
        indent=2,
    )


def validate_node_deployment_draft(node_id: str) -> str:
    """Validate local deployment draft files for obvious safety and completeness issues."""
    draft_dir = DEPLOY_ROOT / node_id
    required_files = ["compose.yaml", ".env.example", "README.md", "preflight-checklist.md", "rollback.md"]
    issues = []
    warnings = []

    if not draft_dir.exists():
        issues.append(
            {
                "code": "missing-draft-dir",
                "message": f"Missing local deployment draft directory: deploy/{node_id}",
            }
        )
    else:
        for filename in required_files:
            if not (draft_dir / filename).exists():
                issues.append(
                    {
                        "code": "missing-draft-file",
                        "file": f"deploy/{node_id}/{filename}",
                    }
                )

        for path in draft_dir.iterdir():
            if path.is_file():
                content = path.read_text(encoding="utf-8")
                if "sk-" in content or "MODEL_API_KEY=" in content and "replace-me" not in content:
                    issues.append(
                        {
                            "code": "possible-secret-in-draft",
                            "file": str(path.relative_to(REPO_ROOT)),
                        }
                    )
                if path.name == "compose.yaml" and '8000:8000"' in content:
                    warnings.append(
                        {
                            "code": "agentos-port-exposed",
                            "file": str(path.relative_to(REPO_ROOT)),
                            "message": "AgentOS draft exposes port 8000; keep it LAN-only and add auth before broader exposure.",
                        }
                    )

    return json.dumps(
        {
            "node_id": node_id,
            "valid": not issues,
            "issue_count": len(issues),
            "warning_count": len(warnings),
            "issues": issues,
            "warnings": warnings,
        },
        ensure_ascii=False,
        indent=2,
    )


def get_home_lab_node(node_id: str) -> str:
    """Return one home-lab node by id, such as local-dev, lan-234, pi-a, or pi-b."""
    inventory = _load_inventory()
    node = _find_node(inventory, node_id)
    if node is not None:
        result = {
            "source": str(_inventory_path().relative_to(REPO_ROOT)),
            "node": node,
        }
        return json.dumps(result, ensure_ascii=False, indent=2)

    known_ids = [node.get("id") for node in inventory.get("nodes", []) if node.get("id")]
    return json.dumps(
        {
            "source": str(_inventory_path().relative_to(REPO_ROOT)),
            "error": f"Unknown node id: {node_id}",
            "known_node_ids": known_ids,
        },
        ensure_ascii=False,
        indent=2,
    )


def list_home_lab_nodes_by_role(role: str) -> str:
    """Return home-lab nodes matching a role, such as development, lan-hub, or edge-worker."""
    inventory = _load_inventory()
    matches = [node for node in inventory.get("nodes", []) if node.get("role") == role]
    known_roles = sorted({node.get("role") for node in inventory.get("nodes", []) if node.get("role")})
    return json.dumps(
        {
            "source": str(_inventory_path().relative_to(REPO_ROOT)),
            "role": role,
            "matches": matches,
            "known_roles": known_roles,
        },
        ensure_ascii=False,
        indent=2,
    )
