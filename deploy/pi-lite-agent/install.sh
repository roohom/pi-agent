#!/usr/bin/env bash
set -euo pipefail

APP_DIR="/opt/piagent-lite"
APP_USER="piagent"

if [ "$(id -u)" -ne 0 ]; then
  echo "Please run with sudo: sudo bash install.sh"
  exit 1
fi

if ! command -v python3 >/dev/null 2>&1; then
  echo "python3 is required."
  exit 1
fi

if ! id "${APP_USER}" >/dev/null 2>&1; then
  useradd --system --create-home --home-dir "${APP_DIR}" --shell /usr/sbin/nologin "${APP_USER}"
fi

mkdir -p "${APP_DIR}"
cp pi_lite_agent.py "${APP_DIR}/pi_lite_agent.py"
cp piagent-lite.service /etc/systemd/system/piagent-lite.service

if [ ! -f "${APP_DIR}/.env" ]; then
  cp .env.example "${APP_DIR}/.env"
  chmod 600 "${APP_DIR}/.env"
fi

chown -R "${APP_USER}:${APP_USER}" "${APP_DIR}"
systemctl daemon-reload
systemctl enable piagent-lite.service

if grep -q "replace-me" "${APP_DIR}/.env"; then
  echo "Installed. Edit ${APP_DIR}/.env, then run: sudo systemctl restart piagent-lite.service"
else
  systemctl restart piagent-lite.service
  echo "Started piagent-lite.service"
fi
