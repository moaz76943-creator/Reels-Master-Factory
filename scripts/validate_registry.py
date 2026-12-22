#!/usr/bin/env python3
"""Validate registry/tools.json — the factory tool registry.

Expected shape: a JSON list of tool objects, or {"tools": [...]}.
Each tool must carry the required fields below (the 29-field schema in
registry/README.md) and one of six classifications: VERIFIED_WORKING,
PARTIALLY_TESTED, RESEARCH_ONLY, FAILED, REJECTED, UNKNOWN.

Tolerance policy (the registry is edited by several people/agents):
  * the literal string "UNKNOWN" is accepted for any field value and only
    reported as a warning — unknowns are recorded, never invented;
  * an unrecognised classification is an error; category is free-form
    (35 domain categories in use);
  * missing fields, duplicate names/ids, and malformed JSON are errors.

Exit: 0 = valid (warnings allowed), 1 = errors, 2 = unreadable input.
Stdlib only.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

CLASSIFICATIONS = ("VERIFIED_WORKING", "PARTIALLY_TESTED", "RESEARCH_ONLY",
                   "FAILED", "REJECTED", "UNKNOWN")
REQUIRED_FIELDS = ("name", "github_url", "category", "description",
                   "license_code", "license_models_weights_assets",
                   "commercial_use", "stars", "stars_verified_at",
                   "last_activity", "runtime_requirements", "ram",
                   "gpu_needed", "cpu_only", "offline", "cost", "install",
                   "usage", "inputs", "outputs", "known_issues",
                   "alternatives", "our_trial_result", "score_100",
                   "score_reasons", "confidence", "last_verified",
                   "version_or_commit_used", "classification")
UNKNOWN = "UNKNOWN"


def load_tools(data) -> list:
    if isinstance(data, dict) and isinstance(data.get("tools"), list):
        return data["tools"]
    if isinstance(data, list):
        return data
    raise ValueError("registry must be a list or an object with a 'tools' list")


def validate(data) -> dict:
    """Validate parsed registry data. Pure function (testable)."""
    tools = load_tools(data)
    errors: list[str] = []
    warnings: list[str] = []
    seen: dict[str, int] = {}
    for i, tool in enumerate(tools):
        label = f"tool[{i}]"
        if not isinstance(tool, dict):
            errors.append(f"{label}: not an object")
            continue
        name = tool.get("name")
        if isinstance(name, str) and name and name != UNKNOWN:
            label = f"tool[{i}] {name!r}"
            if name in seen:
                errors.append(f"{label}: duplicate name (first at tool[{seen[name]}])")
            seen[name] = i
        for field in REQUIRED_FIELDS:
            if field not in tool or tool[field] in (None, ""):
                errors.append(f"{label}: missing required field {field!r}")
            elif tool[field] == UNKNOWN:
                warnings.append(f"{label}: field {field!r} is UNKNOWN")
        cls = tool.get("classification")
        if cls not in CLASSIFICATIONS:
            errors.append(f"{label}: invalid classification {cls!r} "
                          f"(allowed: {', '.join(CLASSIFICATIONS)})")
    return {"tool_count": len(tools), "errors": errors, "warnings": warnings,
            "verdict": "PASS" if not errors else "FAIL"}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="Validate registry/tools.json (29 required fields, six "
                    "classifications, UNKNOWN tolerated as warning).")
    ap.add_argument("file", nargs="?", default="registry/tools.json",
                    help="registry JSON path (default registry/tools.json)")
    ap.add_argument("--json", action="store_true", help="print JSON instead of text")
    args = ap.parse_args(argv)
    try:
        result = validate(json.loads(Path(args.file).read_text(encoding="utf-8")))
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    result = {"file": args.file, **result}
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"{result['verdict']}: {args.file} ({result['tool_count']} tools, "
              f"{len(result['errors'])} error(s), {len(result['warnings'])} warning(s))")
        for e in result["errors"]:
            print(f"  ERROR   {e}")
        for w in result["warnings"]:
            print(f"  WARNING {w}")
    return 0 if result["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
