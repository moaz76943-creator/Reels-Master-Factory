#!/usr/bin/env python3
"""Lightweight multi-style anti-repetition checker and history logger.

Checks a candidate reel_spec.json against recent entries in registry/style_history.json
without bureaucracy: flags only when the exact same style + hook + opening + palette
cluster repeats consecutively, and suggests underused alternatives from style_catalog.json.

Exit: 0 = diverse enough (PASS), 1 = repetition warning (FLAG_SIMILARITY), 2 = bad input.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CATALOG_DEFAULT = ROOT / "registry/style_catalog.json"
HISTORY_DEFAULT = ROOT / "registry/style_history.json"


def _extract_profile(spec: dict) -> dict:
    sp = spec.get("style_profile") or {}
    hooks = spec.get("hooks_compared") or []
    sel_hook = next((h for h in hooks if h.get("selected")), hooks[0] if hooks else {})
    return {
        "reel_id": spec.get("reel_id", ""),
        "version": sp.get("version", "v1"),
        "topic_family": sp.get("topic_family", spec.get("topic", "")),
        "primary_style": sp.get("primary_style", "advanced_motion_graphics"),
        "secondary_styles": list(sp.get("secondary_styles") or []),
        "engine": spec.get("visual_engine", "canvas2d"),
        "hook_type": sp.get("hook_type") or sel_hook.get("type", "unknown"),
        "opening_composition": sp.get("opening_composition", "unknown"),
        "palette_family": sp.get("palette_family", "unknown"),
    }


def check_similarity(
    spec: dict,
    history_path: Path | str = HISTORY_DEFAULT,
    catalog_path: Path | str = CATALOG_DEFAULT,
    window: int = 4,
) -> dict:
    profile = _extract_profile(spec)
    hist_p = Path(history_path)
    entries = []
    if hist_p.is_file():
        entries = (json.loads(hist_p.read_text(encoding="utf-8")).get("entries") or [])[-window:]

    # Compare against entries excluding same reel_id + same version.
    recent = [e for e in entries if not (e.get("reel_id") == profile["reel_id"] and e.get("version") == profile["version"])]
    matches: list[dict] = []
    for e in recent:
        score = 0
        shared = []
        for field, weight in (
            ("primary_style", 30),
            ("engine", 20),
            ("hook_type", 20),
            ("opening_composition", 20),
            ("palette_family", 10),
        ):
            if profile[field] and profile[field] != "unknown" and e.get(field) == profile[field]:
                score += weight
                shared.append(field)
        if score >= 60:
            matches.append({"against": f"{e.get('reel_id')}:{e.get('version')}", "similarity": score, "shared": shared})

    used_styles = {e.get("primary_style") for e in recent}
    suggestions: list[str] = []
    cat_p = Path(catalog_path)
    if cat_p.is_file():
        styles = json.loads(cat_p.read_text(encoding="utf-8")).get("styles") or []
        suggestions = [s["id"] for s in styles if s["id"] not in used_styles and s["id"] != profile["primary_style"]][:4]

    verdict = "FLAG_SIMILARITY" if matches else "PASS_DIVERSE"
    return {
        "profile": profile,
        "compared_count": len(recent),
        "matches": matches,
        "suggested_alternatives": suggestions,
        "verdict": verdict,
    }


def record_reel(spec: dict, history_path: Path | str = HISTORY_DEFAULT,
                date: str = "", status: str = "PROTOTYPE") -> dict:
    profile = _extract_profile(spec)
    profile["date"] = date
    profile["status"] = status
    hist_p = Path(history_path)
    if hist_p.is_file():
        data = json.loads(hist_p.read_text(encoding="utf-8"))
    else:
        data = {"schema_version": 1, "entries": []}
    entries = data.setdefault("entries", [])
    entries = [e for e in entries if not (e.get("reel_id") == profile["reel_id"] and e.get("version") == profile["version"])]
    entries.append(profile)
    data["entries"] = entries
    hist_p.parent.mkdir(parents=True, exist_ok=True)
    hist_p.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return profile


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Check visual style diversity against recent reels.")
    ap.add_argument("spec", help="path to reel_spec.json")
    ap.add_argument("--history", default=str(HISTORY_DEFAULT))
    ap.add_argument("--catalog", default=str(CATALOG_DEFAULT))
    ap.add_argument("--record", action="store_true")
    ap.add_argument("--status", default="PROTOTYPE")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    try:
        spec = json.loads(Path(args.spec).read_text(encoding="utf-8"))
        res = check_similarity(spec, args.history, args.catalog)
        if args.record:
            record_reel(spec, args.history, status=args.status)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(f"{res['verdict']}: style={res['profile']['primary_style']} engine={res['profile']['engine']} "
              f"hook={res['profile']['hook_type']} matches={len(res['matches'])}")
        for m in res["matches"]:
            print(f"  similar to {m['against']} ({m['similarity']}): {', '.join(m['shared'])}")
    return 0 if res["verdict"] == "PASS_DIVERSE" else 1


if __name__ == "__main__":
    sys.exit(main())
