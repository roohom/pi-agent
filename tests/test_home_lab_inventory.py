import json

from app import home_lab_inventory


def test_example_inventory_blocks_deployment_gate(monkeypatch):
    monkeypatch.setattr(home_lab_inventory, "LOCAL_INVENTORY", home_lab_inventory.REPO_ROOT / "missing.local.json")

    result = json.loads(home_lab_inventory.check_node_deployment_gate("pi-a"))

    assert result["source"] == "config/home_lab.example.json"
    assert result["allowed"] is False
    assert any("config/home_lab.example.json" in blocker for blocker in result["blockers"])
    assert "Fill config/home_lab.local.json with real machine details." in result["next_allowed_actions"]


def test_unknown_node_returns_known_node_ids(monkeypatch):
    monkeypatch.setattr(home_lab_inventory, "LOCAL_INVENTORY", home_lab_inventory.REPO_ROOT / "missing.local.json")

    result = json.loads(home_lab_inventory.check_node_deployment_gate("not-a-node"))

    assert result["allowed"] is False
    assert "not-a-node" in result["blockers"][0]
    assert "pi-a" in result["known_node_ids"]
