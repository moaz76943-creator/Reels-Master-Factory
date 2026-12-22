#!/usr/bin/env python3
"""Base utilities for pluggable Reels-Master-Factory render engines.

Provides full-file SHA-256 content digests (never truncated!) so build_reel.py
always invalidates stale renders whenever any line of a scene, engine, runner,
font, spec, timing, or subtitle file changes.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Iterable

ROOT = Path(__file__).resolve().parents[3]


def compute_content_digest(files: Iterable[Path | str], params: dict | None = None,
                           root: Path = ROOT) -> str:
    """Compute a deterministic SHA-256 digest over FULL bytes of every file + params."""
    h = hashlib.sha256()
    resolved: list[tuple[str, Path]] = []
    seen: set[Path] = set()
    for item in files:
        if not item:
            continue
        p = Path(item).resolve()
        if p in seen:
            continue
        seen.add(p)
        try:
            rel = str(p.relative_to(root.resolve()))
        except ValueError:
            rel = p.name
        resolved.append((rel, p))

    for rel, p in sorted(resolved, key=lambda x: x[0]):
        h.update(rel.encode("utf-8"))
        h.update(b"\0")
        if p.is_file():
            data = p.read_bytes()
            h.update(f"len:{len(data)}\0".encode("utf-8"))
            h.update(data)
        else:
            h.update(b"MISSING")
        h.update(b"\n")

    if params is not None:
        h.update(b"PARAMS\0")
        h.update(json.dumps(params, sort_keys=True, ensure_ascii=False).encode("utf-8"))

    return h.hexdigest()[:24]


def resolve_scene_path(scene_module: str | Path, root: Path = ROOT) -> Path:
    """Resolve a repo-relative or absolute scene module path safely."""
    p = Path(str(scene_module).lstrip("/"))
    if p.is_absolute():
        return p
    cand = (root / p).resolve()
    if cand.is_file():
        return cand
    return (Path(scene_module)).resolve()
