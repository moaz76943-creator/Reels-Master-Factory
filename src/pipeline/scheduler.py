#!/usr/bin/env python3
"""Best-first scheduling ranker implementing Owner Rule 2026-12-22.

NEVER oldest-first. Hard-excludes reels lacking:
  * pronunciation_verified == true
  * transitions_verified == true
  * rights_publish_pass == true
  * minimum duration (>=25s cultural, >=10s language)

Ranks eligible reels by:
  1. Cultural 30-40s sweet-spot bonus (+5 rank points)
  2. Independent score_100 (must be > 80)
  3. Newer version / created_at timestamp (newer jumps ahead on ties!)

Exit: 0 = ranked output written, 2 = invalid input. Stdlib only.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def rank_reels(items: list[dict]) -> dict:
    eligible = []
    excluded = []
    for item in items:
        rid = item.get("reel_id", "UNKNOWN")
        kind = item.get("kind", "cultural")
        dur = float(item.get("duration_s") or 0.0)
        score = float(item.get("score_100") or 0.0)
        reasons = []
        if item.get("pronunciation_verified") is not True:
            reasons.append("pronunciation_not_verified")
        if item.get("transitions_verified") is not True:
            reasons.append("transitions_not_verified")
        if item.get("rights_publish_pass") is not True:
            reasons.append("rights_publish_blocked")
        if kind == "cultural" and dur < 25.0:
            reasons.append(f"cultural_too_short ({dur:.1f}s < 25s)")
        if kind == "language" and dur < 10.0:
            reasons.append(f"language_too_short ({dur:.1f}s < 10s)")
        if score <= 80.0:
            reasons.append(f"score_not_above_80 ({score:.1f})")
        if reasons:
            excluded.append({"reel_id": rid, "reasons": reasons})
            continue
        sweet_spot = 5.0 if (kind == "cultural" and 30.0 <= dur <= 40.0) else 0.0
        rank_key = round(score + sweet_spot, 3)
        eligible.append({
            **item,
            "sweet_spot_bonus": sweet_spot,
            "rank_score": rank_key,
        })

    # Best-first; tie-break newest-first (created_at descending), never oldest-first.
    eligible.sort(
        key=lambda x: (x["rank_score"], float(x.get("score_100", 0.0)), str(x.get("created_at", ""))),
        reverse=True,
    )
    return {"eligible": eligible, "excluded": excluded}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Best-first reel scheduling ranker (never oldest-first).")
    ap.add_argument("inventory_json", help="JSON list of reel metadata dicts")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    try:
        items = json.loads(Path(args.inventory_json).read_text(encoding="utf-8"))
        if isinstance(items, dict):
            items = items.get("reels", [])
        res = rank_reels(items)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(f"Eligible ({len(res['eligible'])}):")
        for i, r in enumerate(res["eligible"], 1):
            print(f"  {i}. {r['reel_id']} rank={r['rank_score']} (score={r['score_100']}, dur={r['duration_s']}s)")
        print(f"Excluded ({len(res['excluded'])}):")
        for r in res["excluded"]:
            print(f"  - {r['reel_id']}: {', '.join(r['reasons'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
