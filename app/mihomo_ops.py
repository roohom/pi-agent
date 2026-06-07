"""
Scoped Mihomo operations helpers for the local side-router.
"""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from os import getenv
from pathlib import Path
from typing import Any

CONTROLLER_URL = getenv("MIHOMO_CONTROLLER_URL", "http://127.0.0.1:9090").rstrip("/")
CONTROLLER_SECRET = getenv("MIHOMO_CONTROLLER_SECRET", "")
PROXY_GROUP = getenv("MIHOMO_PROXY_GROUP", "PROXY")
AUTO_GROUP = getenv("MIHOMO_AUTO_GROUP", "AUTO")
DEFAULT_DELAY_URL = getenv("MIHOMO_DELAY_TEST_URL", "https://www.gstatic.com/generate_204")


def _json(data: dict[str, Any]) -> str:
    return json.dumps(data, ensure_ascii=False, indent=2)


def _headers() -> dict[str, str]:
    headers = {"Content-Type": "application/json"}
    if CONTROLLER_SECRET:
        headers["Authorization"] = f"Bearer {CONTROLLER_SECRET}"
    return headers


def _request_json(path: str, method: str = "GET", payload: dict[str, Any] | None = None) -> dict[str, Any]:
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8") if payload is not None else None
    request = urllib.request.Request(
        f"{CONTROLLER_URL}{path}",
        data=body,
        method=method,
        headers=_headers(),
    )
    try:
        with urllib.request.urlopen(request, timeout=8) as response:
            if response.status == 204:
                return {}
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        return {"error": "mihomo-http-error", "status": exc.code, "reason": exc.reason}
    except urllib.error.URLError as exc:
        return {"error": "mihomo-unreachable", "reason": str(exc.reason)}
    except TimeoutError:
        return {"error": "mihomo-timeout"}


def _load_proxies() -> dict[str, Any]:
    data = _request_json("/proxies")
    if "error" in data:
        return data
    return data.get("proxies", {})


def _history_delay_ms(node: dict[str, Any]) -> int | None:
    history = node.get("history") or []
    if not history:
        return None
    delay = history[-1].get("delay")
    return delay if isinstance(delay, int) and delay > 0 else None


def _exists_safely(path: Path) -> bool | None:
    try:
        return path.exists()
    except PermissionError:
        return None


def _node_summary(name: str, node: dict[str, Any], selected: bool = False) -> dict[str, Any]:
    return {
        "name": name,
        "selected": selected,
        "type": node.get("type"),
        "alive": node.get("alive"),
        "delay_ms": _history_delay_ms(node),
    }


def _choose_proxy(proxies: dict[str, Any], query: str) -> str | None:
    query = query.strip()
    group = proxies.get(PROXY_GROUP, {})
    names = group.get("all") or []
    if query.upper() in {"AUTO", "DIRECT"} and query.upper() in names:
        return query.upper()

    exact = [name for name in names if name.casefold() == query.casefold()]
    if exact:
        return exact[0]

    fuzzy = [name for name in names if query.casefold() in name.casefold()]
    alive = sorted(
        [name for name in fuzzy if proxies.get(name, {}).get("alive") is True],
        key=lambda name: _history_delay_ms(proxies.get(name, {})) or 999999,
    )
    return (alive or fuzzy or [None])[0]


def _match_proxy_names(proxies: dict[str, Any], query: str) -> list[str]:
    group = proxies.get(PROXY_GROUP, {})
    names = group.get("all") or []
    query = query.strip()
    if not query:
        selected = group.get("now")
        return [selected] if selected else []
    if query.upper() in {"AUTO", "DIRECT"} and query.upper() in names:
        return [query.upper()]
    exact = [name for name in names if name.casefold() == query.casefold()]
    if exact:
        return exact
    fuzzy = [name for name in names if query.casefold() in name.casefold()]
    return sorted(fuzzy, key=lambda name: _history_delay_ms(proxies.get(name, {})) or 999999)


def get_mihomo_proxy_status() -> str:
    """Return current Mihomo controller, group, and side-router proxy status."""
    proxies = _load_proxies()
    if "error" in proxies:
        return _json({"available": False, **proxies})

    proxy_group = proxies.get(PROXY_GROUP, {})
    auto_group = proxies.get(AUTO_GROUP, {})
    config_path = Path("/etc/mihomo/config.yaml")
    subscription_path = Path("/etc/mihomo/subscription.url")
    return _json(
        {
            "available": True,
            "controller": CONTROLLER_URL,
            "group": {
                "name": PROXY_GROUP,
                "type": proxy_group.get("type"),
                "selected": proxy_group.get("now"),
                "choices": len(proxy_group.get("all") or []),
            },
            "auto_group": {
                "name": AUTO_GROUP,
                "type": auto_group.get("type"),
                "selected": auto_group.get("now"),
                "choices": len(auto_group.get("all") or []),
            },
            "files": {
                "config_exists": _exists_safely(config_path),
                "subscription_url_exists": _exists_safely(subscription_path),
                "file_access_note": "null means the piagent user cannot inspect the root-only Mihomo secret directory",
                "secrets_are_not_returned": True,
            },
        }
    )


def list_mihomo_proxies(keyword: str = "", limit: int = 30) -> str:
    """List Mihomo proxy choices, optionally filtered by keyword."""
    proxies = _load_proxies()
    if "error" in proxies:
        return _json({"available": False, **proxies})

    group = proxies.get(PROXY_GROUP, {})
    selected = group.get("now")
    names = group.get("all") or []
    query = keyword.strip().casefold()
    matches = [name for name in names if not query or query in name.casefold()]
    safe_limit = max(1, min(limit, 100))
    return _json(
        {
            "available": True,
            "group": PROXY_GROUP,
            "selected": selected,
            "keyword": keyword,
            "count": len(matches),
            "returned": min(len(matches), safe_limit),
            "proxies": [_node_summary(name, proxies.get(name, {}), name == selected) for name in matches[:safe_limit]],
        }
    )


def switch_mihomo_proxy(query: str) -> str:
    """Switch Mihomo PROXY group to AUTO, DIRECT, or a matching proxy node."""
    proxies = _load_proxies()
    if "error" in proxies:
        return _json({"available": False, "switched": False, **proxies})

    target = _choose_proxy(proxies, query)
    if target is None:
        return _json(
            {
                "available": True,
                "switched": False,
                "reason": "no matching proxy in PROXY group",
                "query": query,
            }
        )

    result = _request_json(f"/proxies/{urllib.parse.quote(PROXY_GROUP)}", method="PUT", payload={"name": target})
    if "error" in result:
        return _json({"available": True, "switched": False, "target": target, **result})

    time.sleep(0.2)
    updated = _load_proxies()
    selected = updated.get(PROXY_GROUP, {}).get("now") if "error" not in updated else None
    node = _node_summary(target, updated.get(target, {}), target == selected) if "error" not in updated else None
    return _json(
        {
            "available": True,
            "switched": selected == target,
            "group": PROXY_GROUP,
            "target": target,
            "selected": selected,
            "node": node,
        }
    )


def test_mihomo_proxy_delay(query: str = "", timeout_ms: int = 5000, limit: int = 8) -> str:
    """Measure delay for the current proxy or a bounded set of matching Mihomo proxy nodes."""
    proxies = _load_proxies()
    if "error" in proxies:
        return _json({"available": False, **proxies})

    targets = _match_proxy_names(proxies, query)
    safe_limit = max(1, min(limit, 12))
    targets = targets[:safe_limit]
    if not targets:
        return _json({"available": True, "tested": False, "reason": "no matching proxy", "query": query})

    safe_timeout = max(1000, min(timeout_ms, 15000))
    params = urllib.parse.urlencode({"timeout": safe_timeout, "url": DEFAULT_DELAY_URL})
    results = []
    for target in targets:
        if target == "DIRECT":
            results.append({"target": target, "tested": False, "reason": "DIRECT has no proxy delay"})
            continue
        result = _request_json(f"/proxies/{urllib.parse.quote(target)}/delay?{params}")
        if "error" in result:
            results.append({"target": target, "tested": False, **result})
        else:
            results.append({"target": target, "tested": True, "delay_ms": result.get("delay")})

    return _json(
        {
            "available": True,
            "tested": True,
            "query": query,
            "returned": len(results),
            "results": sorted(results, key=lambda item: item.get("delay_ms") or 999999),
            "url": DEFAULT_DELAY_URL,
            "timeout_ms": safe_timeout,
        }
    )
