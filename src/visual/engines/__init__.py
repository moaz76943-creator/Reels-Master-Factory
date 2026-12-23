"""Pluggable visual render engine registry for Reels-Master-Factory."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from src.visual.engines import blender_cli, canvas2d, editorial_studio, threejs_studio, webgl_3d

ENGINES: dict[str, Any] = {
    "canvas2d": canvas2d,
    "webgl_3d": webgl_3d,
    "threejs_studio": threejs_studio,
    "editorial_studio": editorial_studio,
    "blender_cli": blender_cli,
}


@dataclass(frozen=True)
class EngineSelection:
    name: str
    module: Any
    scene_module: str
    scene_variant: str
    render_scale: float
    fallback_used: bool = False


def resolve_engine(
    spec: dict,
    engine_override: str | None = None,
    variant_override: str | None = None,
    scale_override: float | None = None,
) -> EngineSelection:
    """Resolve the active engine and scene cleanly from reel_spec.json."""
    name = engine_override or spec.get("visual_engine") or "canvas2d"
    fallback_used = False
    if name not in ENGINES:
        raise ValueError(f"unknown visual_engine {name!r}; expected one of {sorted(ENGINES)}")

    if name == "blender_cli" and not blender_cli.is_available():
        fb = spec.get("fallback_engine")
        if fb and fb in ENGINES and fb != "blender_cli":
            name = fb
            fallback_used = True

    mod = ENGINES[name]
    scene_module = spec.get("scene_module") or mod.DEFAULT_SCENE
    scene_variant = variant_override or spec.get("scene_variant") or "default"
    raw_scale = scale_override if scale_override is not None else spec.get("render_scale")
    if raw_scale is None:
        render_scale = 0.667 if name in ("webgl_3d", "threejs_studio") else 1.0
    else:
        render_scale = float(raw_scale)
    if not (0.25 <= render_scale <= 2.0):
        raise ValueError(f"render_scale {render_scale} outside safe range [0.25, 2.0]")

    return EngineSelection(
        name=name,
        module=mod,
        scene_module=str(scene_module),
        scene_variant=str(scene_variant),
        render_scale=render_scale,
        fallback_used=fallback_used,
    )


def engine_dependency_files(sel: EngineSelection) -> list[Path]:
    return sel.module.dependency_files(sel.scene_module)
