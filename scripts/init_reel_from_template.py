#!/usr/bin/env python3
"""Scaffold a new Reel project from one of the 4 ready-to-use studio templates."""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.arabic import script_validator  # noqa: E402
from src.quality import viewer_simulator  # noqa: E402

TEMPLATES_DIR = ROOT / "templates" / "reels"


def scaffold_reel(
    template_id: str,
    reel_id: str,
    title: str | None = None,
    topic: str | None = None,
    dest_root: Path | None = None,
) -> dict:
    src_dir = TEMPLATES_DIR / template_id
    if not src_dir.is_dir():
        available = sorted(p.name for p in TEMPLATES_DIR.iterdir() if p.is_dir())
        raise ValueError(f"unknown template {template_id!r}; available: {available}")
    out_root = Path(dest_root) if dest_root else (ROOT / "reels")
    dst_dir = out_root / reel_id
    if dst_dir.exists():
        raise FileExistsError(f"destination already exists: {dst_dir}")
    shutil.copytree(src_dir, dst_dir)

    spec_p = dst_dir / "reel_spec.json"
    spec = json.loads(spec_p.read_text(encoding="utf-8"))
    spec["reel_id"] = reel_id
    if title:
        spec["title"] = title
    if topic:
        spec["topic"] = topic
    spec_p.write_text(json.dumps(spec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    rights_p = dst_dir / "rights_manifest.json"
    if rights_p.is_file():
        rights = json.loads(rights_p.read_text(encoding="utf-8"))
        rights["reel_id"] = reel_id
        rights_p.write_text(json.dumps(rights, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    val = script_validator.validate_spec(spec)
    sim = viewer_simulator.audit_script_engagement(spec)
    return {
        "reel_dir": str(dst_dir),
        "template_id": template_id,
        "script_verdict": val["verdict"],
        "script_errors": val["errors"],
        "viewer_script_score": sim["script_score"],
        "boredom_risk": sim["boredom_risk"],
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Create a new Reel folder from a ready-to-use template.")
    ap.add_argument("--template", required=True, help="e.g. T01_3d_cutaway_machine")
    ap.add_argument("--reel-id", required=True, help="e.g. R0002_my_topic")
    ap.add_argument("--title", default=None)
    ap.add_argument("--topic", default=None)
    ap.add_argument("--dest-root", default=None)
    args = ap.parse_args(argv)
    try:
        res = scaffold_reel(
            args.template, args.reel_id, title=args.title, topic=args.topic,
            dest_root=Path(args.dest_root) if args.dest_root else None,
        )
    except (OSError, ValueError, FileExistsError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0 if res["script_verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
