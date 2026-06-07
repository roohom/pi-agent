# Security Policy

PiAgent is intended for trusted local Raspberry Pi and home-lab environments.
Do not expose AgentOS, the local UI, or the Mihomo controller to the public
internet without additional authentication and network controls.

## Secrets

Never commit:

- `.env` files
- model API keys
- Mihomo controller secrets
- SSH keys
- real local inventory files with private hostnames, IP addresses, or notes
- runtime SQLite databases

Use `example.env` or `deploy/pi-systemd/.env.example` as templates only.

## Reporting Issues

If you find a vulnerability, open a private report if GitHub security advisories
are enabled for the repository. If not, contact the maintainer privately before
posting exploit details in a public issue.

## Operational Boundary

The default Pi local ops agent is mostly read-only. Its only current state-changing
tool is the narrowly scoped Mihomo proxy group switch through the local controller.
New execution-capable tools should include clear preflight checks, bounded inputs,
and rollback notes.
