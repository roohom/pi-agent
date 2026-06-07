# Deployment Draft Package

PiAgent can now generate and validate local deployment draft packages.

Tools:

```text
write_node_deployment_draft(node_id)：把 gate 通过的节点草案写到本地 deploy/<node_id>/
validate_node_deployment_draft(node_id)：校验本地草案包是否完整且没有明显 secret 风险
```

The generated package is local-only:

```text
deploy/<node_id>/
  compose.yaml
  .env.example
  Caddyfile.example
  README.md
  preflight-checklist.md
  rollback.md
```

Service mapping is deterministic:

```text
AgentOS -> agentos-api
PostgreSQL -> postgres
reverse-proxy -> reverse-proxy
worker-agent -> worker-agent
```

This still does not deploy anything. It does not SSH, upload files, run Docker,
restart services, or write real secrets.
