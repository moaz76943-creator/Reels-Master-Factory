#!/usr/bin/env python3
"""Hash every listed video (sha256), emit inventory JSONL + unique-path list.
Duplicates are analyzed once and mapped back in build_index.py."""
import hashlib, json, sys
from pathlib import Path

root = Path.home() / "workspace"
paths = [l.strip() for l in open(sys.argv[1]) if l.strip()]
out_inv, out_uniq = sys.argv[2], sys.argv[3]
seen, uniq = {}, []
with open(out_inv, "w", encoding="utf-8") as fh:
    for i, rel in enumerate(paths, 1):
        p = root / rel
        h = hashlib.sha256()
        try:
            with open(p, "rb") as f:
                for chunk in iter(lambda: f.read(1 << 20), b""):
                    h.update(chunk)
            digest, size, err = h.hexdigest(), p.stat().st_size, None
        except Exception as e:
            digest, size, err = None, None, f"{type(e).__name__}: {e}"
        dup_of = seen.get(digest) if digest else None
        if digest and not dup_of:
            seen[digest] = rel; uniq.append(rel)
        fh.write(json.dumps({"relative_path": rel, "sha256": digest,
                             "file_size_bytes": size, "duplicate_of": dup_of,
                             "error": err}, ensure_ascii=False) + "\n")
        if i % 100 == 0: print(i, "/", len(paths), "unique", len(uniq), flush=True)
Path(out_uniq).write_text("\n".join(uniq) + "\n")
print(f"total={len(paths)} unique={len(uniq)} duplicates={len(paths)-len(uniq)}")
