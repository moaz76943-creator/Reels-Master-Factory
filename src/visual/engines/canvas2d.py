#!/usr/bin/env python3
"""Canvas2D/3D procedural engine adapter (backward-compatible with R0001 v1)."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from src.visual import renderer as legacy_renderer
from src.visual.engines.base import ROOT, resolve_scene_path

DEFAULT_SCENE = "src/visual/scenes/leidenfrost_reel.js"


def dependency_files(scene_module: str = DEFAULT_SCENE) -> list[Path]:
    return [
        ROOT / "src/visual/storyboard_runner.html",
        ROOT / "src/visual/engine_core.js",
        ROOT / "src/visual/renderer.py",
        ROOT / "assets/fonts/Cairo-Variable.ttf",
        resolve_scene_path(scene_module),
    ]


def render_video(
    timing_json: str | Path,
    cues_json: str | Path,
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
    del spec_json, scene_variant, render_scale, start_time_s, duration_s
    metrics = legacy_renderer.render_video(
        timing_json,
        cues_json,
        out_mp4,
        fps=fps,
        preset=preset,
        crf=crf,
        max_frames=max_frames,
        chrome_path=chrome_path,
        scene_module=scene_module,
    )
    metrics["engine"] = "canvas2d"
    metrics["scene_module"] = scene_module
    return metrics
