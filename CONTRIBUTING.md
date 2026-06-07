# Contributing

Thanks for helping make PiAgent more useful on small Raspberry Pi systems.

## Development

```sh
uv venv --python 3.12
source .venv/bin/activate
uv pip install -e ".[dev]"
```

Run checks before opening a pull request:

```sh
python -m ruff check .
python -m mypy app agents main.py deploy/pi-lite-agent/pi_lite_agent.py
python -m pytest
```

## Safety

- Do not commit `.env`, real API keys, Mihomo controller secrets, SSH material, local IP inventories, or runtime databases.
- Keep PiAgent v1 lightweight: systemd, Python venv, SQLite/local files, and a remote OpenAI-compatible model API.
- Prefer read-only operations for new tools. Any machine-changing operation must be narrow, explicit, and documented.
- Keep home-lab deployment helpers as experimental planning tools unless a feature is intentionally promoted into the Raspberry Pi local ops path.
