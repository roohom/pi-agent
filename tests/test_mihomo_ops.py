import json
import urllib.error

from app import mihomo_ops


def test_mihomo_status_reports_unreachable_controller(monkeypatch):
    def raise_unreachable(request, timeout):
        raise urllib.error.URLError("connection refused")

    monkeypatch.setattr(mihomo_ops.urllib.request, "urlopen", raise_unreachable)

    result = json.loads(mihomo_ops.get_mihomo_proxy_status())

    assert result["available"] is False
    assert result["error"] == "mihomo-unreachable"
    assert "connection refused" in result["reason"]


def test_switch_mihomo_proxy_uses_controller_api_only(monkeypatch):
    calls = []
    proxy_payload = {
        "PROXY": {"type": "Selector", "now": "AUTO", "all": ["AUTO", "DIRECT", "Hong Kong 01"]},
        "AUTO": {"type": "UrlTest", "now": "Hong Kong 01", "all": ["Hong Kong 01"]},
        "Hong Kong 01": {"type": "Shadowsocks", "alive": True, "history": [{"delay": 88}]},
        "DIRECT": {"type": "Direct", "alive": True, "history": []},
    }

    def fake_request_json(path, method="GET", payload=None):
        calls.append({"path": path, "method": method, "payload": payload})
        if path == "/proxies":
            return {"proxies": proxy_payload}
        return {}

    monkeypatch.setattr(mihomo_ops, "_request_json", fake_request_json)
    monkeypatch.setattr(mihomo_ops.time, "sleep", lambda seconds: None)

    result = json.loads(mihomo_ops.switch_mihomo_proxy("hong kong"))

    assert result["available"] is True
    assert calls[1] == {
        "path": "/proxies/PROXY",
        "method": "PUT",
        "payload": {"name": "Hong Kong 01"},
    }
    assert all(call["path"].startswith("/proxies") for call in calls)
