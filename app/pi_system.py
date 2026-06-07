"""
Read-only Raspberry Pi system helpers.
"""

import json
import os
import platform
import shutil
import socket
import time
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]


def _json(data: dict[str, Any]) -> str:
    return json.dumps(data, ensure_ascii=False, indent=2)


def _read_text(path: str) -> str | None:
    try:
        return Path(path).read_text(encoding="utf-8").strip()
    except OSError:
        return None


def get_cpu_load() -> str:
    """Return local CPU load averages and CPU count."""
    load_1, load_5, load_15 = os.getloadavg()
    cpu_count = os.cpu_count() or 1
    return _json(
        {
            "load_1m": load_1,
            "load_5m": load_5,
            "load_15m": load_15,
            "cpu_count": cpu_count,
            "load_1m_per_cpu": load_1 / cpu_count,
        }
    )


def get_memory_usage() -> str:
    """Return local memory usage from /proc/meminfo when available."""
    meminfo = _read_text("/proc/meminfo")
    if meminfo is None:
        return _json({"available": False, "reason": "/proc/meminfo is not available on this OS."})

    values_kib = {}
    for line in meminfo.splitlines():
        key, raw_value = line.split(":", 1)
        parts = raw_value.strip().split()
        if parts and parts[0].isdigit():
            values_kib[key] = int(parts[0])

    total = values_kib.get("MemTotal", 0)
    available = values_kib.get("MemAvailable", 0)
    used = max(total - available, 0)
    return _json(
        {
            "available": True,
            "total_mb": round(total / 1024, 1),
            "available_mb": round(available / 1024, 1),
            "used_mb": round(used / 1024, 1),
            "used_percent": round((used / total) * 100, 1) if total else None,
            "swap_total_mb": round(values_kib.get("SwapTotal", 0) / 1024, 1),
            "swap_free_mb": round(values_kib.get("SwapFree", 0) / 1024, 1),
        }
    )


def get_disk_usage(path: str = "/") -> str:
    """Return disk usage for a local path, defaulting to the root filesystem."""
    usage = shutil.disk_usage(path)
    return _json(
        {
            "path": path,
            "total_gb": round(usage.total / 1024**3, 2),
            "used_gb": round(usage.used / 1024**3, 2),
            "free_gb": round(usage.free / 1024**3, 2),
            "used_percent": round((usage.used / usage.total) * 100, 1) if usage.total else None,
        }
    )


def get_system_uptime() -> str:
    """Return local system uptime when /proc/uptime is available."""
    uptime_text = _read_text("/proc/uptime")
    if uptime_text is None:
        return _json({"available": False, "reason": "/proc/uptime is not available on this OS."})

    uptime_seconds = float(uptime_text.split()[0])
    return _json(
        {
            "available": True,
            "uptime_seconds": round(uptime_seconds),
            "uptime_hours": round(uptime_seconds / 3600, 2),
            "boot_time_epoch": round(time.time() - uptime_seconds),
        }
    )


def get_cpu_temperature() -> str:
    """Return Raspberry Pi CPU temperature from thermal sysfs when available."""
    raw_temp = _read_text("/sys/class/thermal/thermal_zone0/temp")
    if raw_temp is None or not raw_temp.isdigit():
        return _json(
            {
                "available": False,
                "reason": "/sys/class/thermal/thermal_zone0/temp is not available.",
            }
        )

    celsius = int(raw_temp) / 1000
    return _json(
        {
            "available": True,
            "celsius": round(celsius, 1),
            "fahrenheit": round((celsius * 9 / 5) + 32, 1),
        }
    )


def get_network_summary() -> str:
    """Return hostname, local addresses, and network interface counters."""
    hostname = socket.gethostname()
    addresses = []
    try:
        addresses = sorted(
            {
                str(info[4][0])
                for info in socket.getaddrinfo(hostname, None)
                if isinstance(info[4][0], str) and ":" not in info[4][0]
            }
        )
    except socket.gaierror:
        addresses = []
    interfaces: list[dict[str, str | float]] = []
    net_dev = _read_text("/proc/net/dev")
    if net_dev:
        for line in net_dev.splitlines()[2:]:
            name, counters = line.split(":", 1)
            parts = counters.split()
            interfaces.append(
                {
                    "name": name.strip(),
                    "rx_mb": round(int(parts[0]) / 1024**2, 2),
                    "tx_mb": round(int(parts[8]) / 1024**2, 2),
                }
            )

    return _json(
        {
            "hostname": hostname,
            "addresses": addresses,
            "interfaces": interfaces,
        }
    )


def get_process_summary(limit: int = 8) -> str:
    """Return top local processes by resident memory using /proc."""
    processes: list[dict[str, str | int | float]] = []
    for proc_dir in Path("/proc").iterdir() if Path("/proc").exists() else []:
        if not proc_dir.name.isdigit():
            continue
        status = _read_text(str(proc_dir / "status"))
        if not status:
            continue
        fields = {}
        for line in status.splitlines():
            if ":" in line:
                key, value = line.split(":", 1)
                fields[key] = value.strip()
        rss_kib = int(fields.get("VmRSS", "0 kB").split()[0])
        processes.append(
            {
                "pid": int(proc_dir.name),
                "name": fields.get("Name", "unknown"),
                "rss_mb": round(rss_kib / 1024, 1),
            }
        )

    return _json(
        {
            "available": bool(processes),
            "top_by_memory": sorted(processes, key=lambda item: float(item["rss_mb"]), reverse=True)[:limit],
        }
    )


def get_system_health_summary() -> str:
    """Return a compact local health summary from read-only system tools."""
    cpu = json.loads(get_cpu_load())
    memory = json.loads(get_memory_usage())
    disk = json.loads(get_disk_usage("/"))
    temperature = json.loads(get_cpu_temperature())

    warnings = []
    if cpu.get("load_1m_per_cpu", 0) > 1.5:
        warnings.append("CPU load is high for the available core count.")
    if memory.get("used_percent") and memory["used_percent"] > 85:
        warnings.append("Memory usage is high.")
    if disk.get("used_percent") and disk["used_percent"] > 85:
        warnings.append("Root disk usage is high.")
    if temperature.get("available") and temperature.get("celsius", 0) > 75:
        warnings.append("CPU temperature is high.")

    return _json(
        {
            "host": {
                "hostname": socket.gethostname(),
                "platform": platform.platform(),
                "python": platform.python_version(),
            },
            "cpu": cpu,
            "memory": memory,
            "disk": disk,
            "temperature": temperature,
            "warnings": warnings,
            "status": "attention-needed" if warnings else "ok",
        }
    )


def generate_pi_systemd_deployment_draft() -> str:
    """Return a lightweight systemd/venv deployment draft for a 1GB Raspberry Pi."""
    service_unit = """[Unit]
Description=PiAgent local ops agent
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
WorkingDirectory=/opt/piagent
EnvironmentFile=/opt/piagent/.env
ExecStart=/opt/piagent/.venv/bin/python main.py
Restart=on-failure
RestartSec=5
User=piagent
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=full
ReadWritePaths=/opt/piagent

[Install]
WantedBy=multi-user.target
"""

    install_steps = "Run from the project root on the Raspberry Pi: sudo bash deploy/pi-systemd/install.sh"

    return _json(
        {
            "target": "1GB Raspberry Pi",
            "strategy": "systemd + Python venv + remote LLM API",
            "avoid": ["Docker Compose", "PostgreSQL", "reverse proxy", "local LLM"],
            "artifacts": [
                {
                    "path": "deploy/pi-systemd/piagent.service",
                    "kind": "systemd-unit",
                    "content": service_unit,
                },
                {
                    "path": "deploy/pi-systemd/install.sh",
                    "kind": "install-script",
                    "content": install_steps,
                },
            ],
            "notes": [
                "Keep real API keys only in /opt/piagent/.env on the Pi.",
                "Run one local ops agent first; avoid multi-agent workloads on 1GB RAM.",
                "Use read-only tools first: CPU, memory, disk, temperature, network, process summary.",
            ],
        }
    )
