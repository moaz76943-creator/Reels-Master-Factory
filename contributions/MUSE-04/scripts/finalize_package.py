#!/usr/bin/env python3
"""Privacy/rights scan + MANIFEST.json for the public contribution package.
Fails (exit 2) on emails, tokens, key-like strings, or video files inside."""
import hashlib, json, re, sys
from pathlib import Path

B = Path(__file__).resolve().parent.parent
BAD = [
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"), "email"),
    (re.compile(r"(?i)(api[_-]?key|access[_-]?token|bearer\s+[A-Za-z0-9._-]{16,}|ghp_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9]{20,})"), "secret-like"),
    (re.compile(r"/home/" + "hatch"), "absolute_home_path"),
]
problems, files = [], []
for p in sorted(B.rglob("*")):
    if not p.is_file() or p.name == "MANIFEST.json":
        continue
    rel = str(p.relative_to(B))
    if p.suffix.lower() in {".mp4", ".mov", ".mkv", ".webm", ".avi", ".m4v", ".mp3", ".wav"}:
        problems.append(f"media_file_in_public_package: {rel}")
        continue
    data = p.read_bytes()
    files.append({"path": rel, "bytes": len(data),
                  "sha256": hashlib.sha256(data).hexdigest()})
    if p.suffix.lower() in {".md", ".json", ".csv", ".py", ".txt", ".jsonl"}:
        text = data.decode("utf-8", errors="ignore")
        for rx, label in BAD:
            for m in rx.finditer(text):
                # script_first_sentence etc. are content, not contacts; emails still flagged
                problems.append(f"{label}: {rel}: ...{text[max(0,m.start()-30):m.end()+10]!r}")
manifest = {"account_id": "MUSE-04", "package": "contributions/MUSE-04",
            "generated": "2026-12-22 Asia/Amman", "file_count": len(files),
            "total_bytes": sum(f["bytes"] for f in files), "files": files,
            "privacy_scan_problems": problems,
            "contains_videos": False,
            "note": "Public-safe index/measurements only; originals stay in account workspace."}
(B / "MANIFEST.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"files={len(files)} bytes={manifest['total_bytes']} problems={len(problems)}")
for p in problems[:40]: print("PROBLEM", p)
sys.exit(2 if problems else 0)
