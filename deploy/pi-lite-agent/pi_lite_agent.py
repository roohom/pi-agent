#!/usr/bin/env python3
"""
PiAgent Lite.

Python 3.7-compatible local Raspberry Pi ops agent.
"""

import json
import os
import shutil
import socket
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer


def read_env(path):
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as env_file:
        for line in env_file:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            os.environ.setdefault(key, value)


read_env(os.environ.get("PIAGENT_ENV", "/opt/piagent-lite/.env"))


def json_bytes(payload, status=200):
    return status, json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")


def read_text(path):
    try:
        with open(path, encoding="utf-8") as text_file:
            return text_file.read().strip()
    except OSError:
        return None


def cpu_load():
    load_1, load_5, load_15 = os.getloadavg()
    cpu_count = os.cpu_count() or 1
    return {
        "load_1m": load_1,
        "load_5m": load_5,
        "load_15m": load_15,
        "cpu_count": cpu_count,
        "load_1m_per_cpu": load_1 / cpu_count,
    }


def memory_usage():
    meminfo = read_text("/proc/meminfo")
    if not meminfo:
        return {"available": False}
    values = {}
    for line in meminfo.splitlines():
        key, raw = line.split(":", 1)
        parts = raw.strip().split()
        if parts and parts[0].isdigit():
            values[key] = int(parts[0])
    total = values.get("MemTotal", 0)
    available = values.get("MemAvailable", 0)
    used = max(total - available, 0)
    return {
        "available": True,
        "total_mb": round(total / 1024.0, 1),
        "available_mb": round(available / 1024.0, 1),
        "used_mb": round(used / 1024.0, 1),
        "used_percent": round((used / float(total)) * 100, 1) if total else None,
        "swap_total_mb": round(values.get("SwapTotal", 0) / 1024.0, 1),
        "swap_free_mb": round(values.get("SwapFree", 0) / 1024.0, 1),
    }


def disk_usage(path="/"):
    usage = shutil.disk_usage(path)
    return {
        "path": path,
        "total_gb": round(usage.total / 1024.0**3, 2),
        "used_gb": round(usage.used / 1024.0**3, 2),
        "free_gb": round(usage.free / 1024.0**3, 2),
        "used_percent": round((usage.used / float(usage.total)) * 100, 1) if usage.total else None,
    }


def cpu_temperature():
    raw = read_text("/sys/class/thermal/thermal_zone0/temp")
    if not raw or not raw.isdigit():
        return {"available": False}
    celsius = int(raw) / 1000.0
    return {"available": True, "celsius": round(celsius, 1)}


def uptime():
    raw = read_text("/proc/uptime")
    if not raw:
        return {"available": False}
    seconds = float(raw.split()[0])
    return {"available": True, "uptime_seconds": int(seconds), "uptime_hours": round(seconds / 3600.0, 2)}


def network_summary():
    hostname = socket.gethostname()
    addresses = []
    try:
        addresses = sorted(
            set(
                str(info[4][0])
                for info in socket.getaddrinfo(hostname, None)
                if isinstance(info[4][0], str) and ":" not in info[4][0]
            )
        )
    except socket.gaierror:
        addresses = []
    return {"hostname": hostname, "addresses": addresses}


def status_snapshot():
    data = {
        "host": network_summary(),
        "cpu": cpu_load(),
        "memory": memory_usage(),
        "disk": disk_usage("/"),
        "temperature": cpu_temperature(),
        "uptime": uptime(),
    }
    warnings = []
    if data["cpu"]["load_1m_per_cpu"] > 1.5:
        warnings.append("CPU load is high.")
    if data["memory"].get("used_percent") and data["memory"]["used_percent"] > 85:
        warnings.append("Memory usage is high.")
    if data["disk"].get("used_percent") and data["disk"]["used_percent"] > 85:
        warnings.append("Disk usage is high.")
    if data["temperature"].get("available") and data["temperature"].get("celsius", 0) > 75:
        warnings.append("CPU temperature is high.")
    data["warnings"] = warnings
    data["status"] = "attention-needed" if warnings else "ok"
    return data


def deterministic_reply(message, status):
    memory = status["memory"]
    disk = status["disk"]
    temp = status["temperature"]
    temp_text = "不可用"
    if temp.get("available"):
        temp_text = "{}°C".format(temp["celsius"])
    warnings = status.get("warnings") or ["暂无明显告警"]
    return (
        "我在这台树莓派上做了只读检查。\n\n"
        "- CPU load 1m: {load:.2f}，每核心约 {per_cpu:.2f}\n"
        "- 内存: {used}/{total} MB，使用率 {mem_pct}%\n"
        "- 磁盘: {disk_used}/{disk_total} GB，使用率 {disk_pct}%\n"
        "- 温度: {temp}\n"
        "- Uptime: {uptime} 小时\n"
        "- 状态: {state}\n"
        "- 提醒: {warnings}\n\n"
        "收到的问题：{message}"
    ).format(
        load=status["cpu"]["load_1m"],
        per_cpu=status["cpu"]["load_1m_per_cpu"],
        used=memory.get("used_mb"),
        total=memory.get("total_mb"),
        mem_pct=memory.get("used_percent"),
        disk_used=disk.get("used_gb"),
        disk_total=disk.get("total_gb"),
        disk_pct=disk.get("used_percent"),
        temp=temp_text,
        uptime=status["uptime"].get("uptime_hours"),
        state=status["status"],
        warnings="; ".join(warnings),
        message=message,
    )


def llm_reply(message, status):
    api_key = os.environ.get("MODEL_API_KEY", "")
    base_url = os.environ.get("MODEL_BASE_URL", "").rstrip("/")
    model_id = os.environ.get("MODEL_ID", "")
    if not api_key or not base_url or not model_id or "replace-me" in api_key + base_url + model_id:
        return None

    payload = {
        "model": model_id,
        "messages": [
            {
                "role": "system",
                "content": "你是运行在树莓派上的本机运维助手。只基于提供的只读状态回答，不声称执行修改。",
            },
            {
                "role": "user",
                "content": "用户问题：{}\n\n本机状态 JSON：{}".format(message, json.dumps(status, ensure_ascii=False)),
            },
        ],
        "temperature": 0.2,
    }
    request = urllib.request.Request(
        base_url + "/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Authorization": "Bearer " + api_key, "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            data = json.loads(response.read().decode("utf-8"))
            return data["choices"][0]["message"]["content"]
    except (urllib.error.URLError, KeyError, IndexError, ValueError) as exc:
        return "LLM 调用失败，以下是确定性只读检查结果。\n\n" + deterministic_reply(message, status) + "\n\n错误：{}".format(exc)


class Handler(BaseHTTPRequestHandler):
    def _send(self, status, body):
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/health":
            status, body = json_bytes({"ok": True, "service": "piagent-lite", "time": int(time.time())})
        elif self.path == "/status":
            status, body = json_bytes(status_snapshot())
        else:
            status, body = json_bytes({"error": "not found"}, 404)
        self._send(status, body)

    def do_POST(self):
        if self.path != "/chat":
            status, body = json_bytes({"error": "not found"}, 404)
            self._send(status, body)
            return
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length).decode("utf-8") if length else "{}"
        try:
            payload = json.loads(raw)
        except ValueError:
            payload = {}
        message = payload.get("message", "")
        snapshot = status_snapshot()
        reply = llm_reply(message, snapshot) or deterministic_reply(message, snapshot)
        status, body = json_bytes({"reply": reply, "status": snapshot})
        self._send(status, body)

    def log_message(self, fmt, *args):
        return


def main():
    host = os.environ.get("PIAGENT_HOST", "0.0.0.0")
    port = int(os.environ.get("PIAGENT_PORT", "8000"))
    server = HTTPServer((host, port), Handler)
    print("piagent-lite listening on {}:{}".format(host, port), flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
