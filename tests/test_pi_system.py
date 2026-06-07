import json

from app import pi_system


def test_memory_usage_reports_unavailable_when_proc_meminfo_is_missing(monkeypatch):
    monkeypatch.setattr(pi_system, "_read_text", lambda path: None if path == "/proc/meminfo" else "")

    result = json.loads(pi_system.get_memory_usage())

    assert result == {"available": False, "reason": "/proc/meminfo is not available on this OS."}


def test_cpu_temperature_reports_unavailable_when_thermal_file_is_missing(monkeypatch):
    monkeypatch.setattr(pi_system, "_read_text", lambda path: None)

    result = json.loads(pi_system.get_cpu_temperature())

    assert result["available"] is False
    assert "thermal_zone0" in result["reason"]


def test_system_health_summary_is_structured_when_linux_proc_files_are_missing(monkeypatch):
    monkeypatch.setattr(pi_system, "_read_text", lambda path: None)

    result = json.loads(pi_system.get_system_health_summary())

    assert result["host"]["hostname"]
    assert result["cpu"]["cpu_count"] >= 1
    assert result["memory"]["available"] is False
    assert result["temperature"]["available"] is False
    assert result["status"] in {"ok", "attention-needed"}
    assert isinstance(result["warnings"], list)
