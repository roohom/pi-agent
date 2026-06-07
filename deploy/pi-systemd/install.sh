#!/usr/bin/env bash
set -euo pipefail

APP_DIR="/opt/piagent"
APP_USER="piagent"
SERVICE_FILE="/etc/systemd/system/piagent.service"

if [ "$(id -u)" -ne 0 ]; then
  echo "Please run with sudo: sudo bash deploy/pi-systemd/install.sh"
  exit 1
fi

if ! command -v python3 >/dev/null 2>&1; then
  echo "python3 is required. Install it first with: sudo apt install python3 python3-venv"
  exit 1
fi

if command -v apt-get >/dev/null 2>&1; then
  apt-get update
  apt-get install -y python3-venv python3-pip ca-certificates tar
fi

PYTHON_VERSION="$(python3 - <<'PY'
import sys
print(f"{sys.version_info.major}.{sys.version_info.minor}")
PY
)"

python3 - <<'PY'
import sys
if sys.version_info < (3, 11):
    raise SystemExit("Python 3.11+ is required.")
PY

if ! id "${APP_USER}" >/dev/null 2>&1; then
  useradd --system --create-home --home-dir "${APP_DIR}" --shell /usr/sbin/nologin "${APP_USER}"
fi

mkdir -p "${APP_DIR}"
tar \
  --exclude ".git" \
  --exclude ".venv" \
  --exclude "venv" \
  --exclude "__pycache__" \
  --exclude ".env" \
  -cf - . | tar -xf - -C "${APP_DIR}"

chown -R "${APP_USER}:${APP_USER}" "${APP_DIR}"

sudo -u "${APP_USER}" python3 -m venv "${APP_DIR}/.venv"
sudo -u "${APP_USER}" "${APP_DIR}/.venv/bin/python" -m pip install --upgrade pip
sudo -u "${APP_USER}" "${APP_DIR}/.venv/bin/python" -m pip install -e "${APP_DIR}"

if [ ! -f "${APP_DIR}/.env" ]; then
  cp "${APP_DIR}/deploy/pi-systemd/.env.example" "${APP_DIR}/.env"
  chown "${APP_USER}:${APP_USER}" "${APP_DIR}/.env"
  chmod 600 "${APP_DIR}/.env"
  echo "Created ${APP_DIR}/.env from template. Edit it with real MiMo/OpenAI-compatible values, then restart."
fi

cp "${APP_DIR}/deploy/pi-systemd/piagent.service" "${SERVICE_FILE}"
systemctl daemon-reload
systemctl enable piagent.service

if grep -q "replace-me" "${APP_DIR}/.env"; then
  echo "Install complete, but ${APP_DIR}/.env still contains placeholders."
  echo "Edit it, then run: sudo systemctl start piagent.service"
else
  systemctl restart piagent.service
  echo "PiAgent started. Check status with: sudo systemctl status piagent.service"
fi

echo "Python detected: ${PYTHON_VERSION}"
