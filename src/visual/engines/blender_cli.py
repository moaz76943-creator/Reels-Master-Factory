#!/usr/bin/env python3
"""Optional headless Blender 4.0+ CLI adapter for photorealistic/Cycles 3D shots.

Gracefully raises an actionable error if Blender is not installed on a MUSE host
so build_reel.py can fall back to webgl_3d or canvas2d when configured.
"""
from __future__ import annotations

import shutil
import subprocess
import time
from pathlib import Path
from typing import Any

from src.visual.engines.base import ROOT, resolve_scene_path

DEFAULT_SCENE = "src/visual/scenes/blender_probe_scene.py"


def dependency_files(scene_module: str = DEFAULT_SCENE) -> list[Path]:
    return [
        ROOT / "src/visual/engines/blender_cli.py",
        resolve_scene_path(scene_module),
    ]


def is_available() -> bool:
    return shutil.which("blender") is not None


def render_video(
    timing_json: str | Path | None,
    cues_json: str | Path | None,
    out_mp4: str | Path,
    scene_module: str = DEFAULT_SCENE,
    spec_json: str | Path | None = None,
    scene_variant: str = "default",
    render_scale: float = 1.0,
    fps: int = 30,
    preset: str = "medium",
    crf: int = 18,
    max_frames: int | None = None,
    start_time_s: float = 0.0,
    duration_s: float | None = None,
    chrome_path: str | None = None,
) -> dict[str, Any]:
    del cues_json, spec_json, preset, crf, start_time_s, chrome_path
    blender = shutil.which("blender")
    if blender is None:
        raise RuntimeError(
            "blender not found on PATH; install blender (apt install blender) or set "
            "fallback_engine='webgl_3d' in reel_spec.json"
        )
    scene_p = resolve_scene_path(scene_module)
    out_p = Path(out_mp4).resolve()
    out_p.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        blender, "-b", "--python", str(scene_p), "--",
        "--out", str(out_p),
        "--fps", str(fps),
        "--scale", str(render_scale),
        "--variant", scene_variant,
    ]
    if timing_json:
        cmd.extend(["--timing", str(Path(timing_json).resolve())])
    if max_frames is not None:
        cmd.extend(["--max-frames", str(max_frames)])
    if duration_s is not None:
        cmd.extend(["--duration", str(duration_s)])
    t0 = time.time()
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"blender failed (rc={proc.returncode}): {proc.stderr[-600:]}")
    return {
        "engine": "blender_cli",
        "scene_module": scene_module,
        "output": str(out_p),
        "wall_time_s": round(time.time() - t0, 2),
        "fps": fps,
        "file_size_bytes": out_p.stat().st_size if out_p.is_file() else 0,
        "font_loaded": None,
    }
