# Inventory Validation

## Why Validate Inventory?

Planning agents should not treat an incomplete machine inventory as deployment-ready.

PiAgent now has a deterministic validation tool:

```python
validate_home_lab_inventory()
```

It lives in:

```text
app/home_lab_inventory.py
```

The tool checks the active inventory file and returns structured JSON with:

```text
valid
issue_count
warning_count
issues
warnings
```

## What It Checks

The validator checks:

```text
whether the project is still using config/home_lab.example.json
whether nodes exist
whether required node fields are present
whether node ids are unique
whether expected roles are represented
whether statuses and roles are known values
whether deployment targets are marked ready
whether security_baseline exists
```

## Issues Vs Warnings

Issues block safe deployment planning.

Warnings call out things that may still be acceptable during early learning.

For example:

```text
using-example-inventory -> issue
lan-234 status is planned -> warning
```

This distinction is useful because not every imperfection should stop local learning, but some should stop deployment.

## Why This Is Better Than Prompt-Only Safety

Without validation, the model can only infer risk from text.

With validation, the agent can call deterministic code:

```text
user asks about deployment safety
  -> agent calls validate_home_lab_inventory()
  -> tool returns structured issues and warnings
  -> agent explains the result
```

The model still explains and prioritizes, but the facts come from code.

## Design Rule

Use deterministic tools for facts and gates.

Use the model for interpretation, prioritization, and explanation.

That keeps safety checks more reliable as PiAgent moves toward real machines.
