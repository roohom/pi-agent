# PiAgent Docs

This directory keeps learning notes and design records while building PiAgent.
For the first open-source release, the main product path is the lightweight
Raspberry Pi local operations agent. Multi-node home-lab planning and deployment
draft helpers are experimental learning material unless a document says
otherwise.

## Notes

- [Context Provider Pattern](context-provider-pattern.md): how Agno wraps a context source behind a query tool and, by default, a sub-agent.
- [Direct Tools Pattern](direct-tools-pattern.md): how an agent calls explicit Python functions for narrow capabilities.
- [Pi Local Ops Agent](pi-local-ops-agent.md): the current focused direction for a 1GB Raspberry Pi systemd/venv local ops agent.
- [Inventory Validation](inventory-validation.md): how deterministic validation turns inventory data into safety gates.
- [Node Status And Deployment Gates](node-status-and-deployment-gates.md): how node lifecycle states control deployment eligibility.
- [Deployment Plan Tool Pattern](deployment-plan-tool-pattern.md): how gate-checked tools produce read-only deployment plan skeletons.
- [Artifact Template Tool Pattern](artifact-template-tool-pattern.md): how gate-checked tools return compose/env drafts without writing files or secrets.
- [Deployment Draft Package](deployment-draft-package.md): how local deploy draft packages are written and validated.
- [Reusable Tools And Agent Roles](reusable-tools-and-agent-roles.md): why tools are reusable capabilities and agents are role-specific orchestrators.
- [Ops Safety Boundary](ops-safety-boundary.md): why PiAgent starts with read-only safety review before execution tools.
- [Tool Calling Mental Model](tool-calling-mental-model.md): how the model chooses tools, how Agno executes them, and why tool descriptions matter.
