# PiAgent systemd deployment

This is the lightweight deployment path for a 1GB Raspberry Pi.

It uses:

```text
systemd
Python venv
SQLite/local files
remote OpenAI-compatible model API
pi-local-ops only
```

It avoids:

```text
Docker Compose
PostgreSQL
reverse proxy
local LLM
multi-agent platform mode
```

## Install

On the Raspberry Pi, from the project root:

```sh
sudo bash deploy/pi-systemd/install.sh
```

Then edit:

```sh
sudo nano /opt/piagent/.env
```

Fill real values for:

```text
MODEL_API_KEY
MODEL_BASE_URL
MODEL_ID
```

Start or restart:

```sh
sudo systemctl restart piagent.service
```

## Check

```sh
sudo systemctl status piagent.service
curl -s http://127.0.0.1:8000/health
```

If you want LAN access, set this in `/opt/piagent/.env` only on a trusted LAN or VPN:

```text
AGENTOS_HOST=0.0.0.0
```

Then:

```sh
sudo systemctl restart piagent.service
```
