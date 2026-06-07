# PiAgent

PiAgent is a lightweight local operations AI agent for Raspberry Pi, focused on
safe read-only system inspection, Mihomo side-router operations, and a small
AgentOS web console.

The v1 target is a 1GB Raspberry Pi running `systemd + Python venv + SQLite` and
using a remote OpenAI-compatible model API. Docker Compose, PostgreSQL, reverse
proxies, and local LLMs are intentionally not part of the default Pi path.

## Features

- Local Agno AgentOS server with a small bundled web UI at `/ui/`.
- `pi-local-ops` agent for CPU, memory, disk, temperature, uptime, network,
  process, and health summaries.
- Scoped Mihomo controller tools for proxy status, proxy listing, delay testing,
  and switching the configured `PROXY` group.
- SQLite-backed local sessions and metrics.
- Raspberry Pi systemd installer for `/opt/piagent`.
- Experimental home-lab inventory and deployment-planning tools for learning and
  design notes.

## Quick Start

```sh
cp example.env .env
```

Fill `.env` with an OpenAI-compatible model gateway:

```env
MODEL_PROVIDER=openai-compatible
MODEL_API_KEY=
MODEL_BASE_URL=
MODEL_ID=
PIAGENT_AGENT_MODE=pi-local
```

Install and run locally:

```sh
uv venv --python 3.12
source .venv/bin/activate
uv pip install -e ".[dev]"
python main.py
```

The console script is also available after installation:

```sh
pi-agent
```

Open:

```text
http://localhost:8000/docs
http://localhost:8000/ui/
```

## Raspberry Pi Install

On the Raspberry Pi, clone or copy this repository and run:

```sh
sudo bash deploy/pi-systemd/install.sh
```

Then edit the generated environment file:

```sh
sudo nano /opt/piagent/.env
sudo systemctl restart piagent.service
```

Check the service:

```sh
sudo systemctl status piagent.service
curl -s http://127.0.0.1:8000/health
```

For a 1GB Pi, keep:

```env
PIAGENT_AGENT_MODE=pi-local
```

Use `AGENTOS_HOST=0.0.0.0` only on a trusted LAN or VPN.

## Mihomo Configuration

PiAgent can talk to a local Mihomo controller. Configure these variables in
`.env` or `/opt/piagent/.env`:

```env
MIHOMO_CONTROLLER_URL=http://127.0.0.1:9090
MIHOMO_CONTROLLER_SECRET=
MIHOMO_PROXY_GROUP=PROXY
MIHOMO_AUTO_GROUP=AUTO
```

The Mihomo tools do not read or return subscription secrets. The only
state-changing Mihomo tool switches the configured proxy group through the local
controller API.

## Safety Boundary

PiAgent v1 is mostly read-only. It can inspect local system state and Mihomo
status, but it does not install packages, edit files, restart services, run
shell commands, deploy containers, or connect over SSH.

Do not commit:

- `.env` files
- real model API keys
- Mihomo controller secrets
- SSH keys
- local inventory files with real hostnames/IPs
- runtime databases under `tmp/`

## Development

Run checks before committing:

```sh
python -m ruff check .
python -m mypy app agents main.py deploy/pi-lite-agent/pi_lite_agent.py
python -m pytest
```

This repository also includes GitHub Actions CI for Python 3.11 and 3.12.

## Experimental Docs

The `docs/` directory contains learning notes and experimental home-lab planning
patterns, including inventory validation and deployment gates. These are useful
for designing future multi-node workflows, but the default v1 product path is
the Raspberry Pi local operations agent.
