"""Reusable headless Blender 4.0+ Cycles CPU probe & starter template.

Renders a physical glass/water sphere levitating above a brushed stainless steel
plate with warm amber key + cool cyan rim lights. Used both for CPU benchmarking
and as a starter template for MUSE accounts with Blender or GPU access.
"""
import argparse
import json
import math
import sys
import time
from pathlib import Path


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--samples", type=int, default=16)
    ap.add_argument("--variant", default="still")
    ap.add_argument("--timing", default=None)
    ap.add_argument("--max-frames", type=int, default=1)
    ap.add_argument("--duration", type=float, default=None)
    return ap.parse_args(argv)


def main():
    import bpy  # type: ignore

    args = parse_args()
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = args.samples
    scene.cycles.use_denoising = False  # safe across minimal apt builds lacking OIDN
    scene.cycles.max_bounces = 6
    scene.cycles.transmission_bounces = 6
    scene.render.resolution_x = int(round(1080 * args.scale))
    scene.render.resolution_y = int(round(1920 * args.scale))
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG" if args.out.endswith(".png") else "FFMPEG"

    # Dark studio world.
    world = bpy.data.worlds.new("Studio")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.01, 0.014, 0.024, 1.0)
        bg.inputs[1].default_value = 0.6

    # Brushed steel plane.
    bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=2.4, depth=0.18, location=(0, 0, -0.09))
    plate = bpy.context.active_object
    mat_steel = bpy.data.materials.new("BrushedSteel")
    mat_steel.use_nodes = True
    bsdf_s = mat_steel.node_tree.nodes.get("Principled BSDF")
    if bsdf_s:
        bsdf_s.inputs["Base Color"].default_value = (0.45, 0.48, 0.52, 1.0)
        bsdf_s.inputs["Metallic"].default_value = 0.96
        bsdf_s.inputs["Roughness"].default_value = 0.24
    plate.data.materials.append(mat_steel)

    # Levitating optical water droplet (flattened oblate sphere).
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=0.45, location=(0, 0, 0.42))
    drop = bpy.context.active_object
    drop.scale = (1.18, 1.18, 0.78)
    bpy.ops.object.shade_smooth()
    mat_water = bpy.data.materials.new("Water")
    mat_water.use_nodes = True
    bsdf_w = mat_water.node_tree.nodes.get("Principled BSDF")
    if bsdf_w:
        bsdf_w.inputs["Base Color"].default_value = (0.78, 0.93, 1.0, 1.0)
        bsdf_w.inputs["Roughness"].default_value = 0.02
        bsdf_w.inputs["IOR"].default_value = 1.333
        if "Transmission Weight" in bsdf_w.inputs:
            bsdf_w.inputs["Transmission Weight"].default_value = 0.98
        elif "Transmission" in bsdf_w.inputs:
            bsdf_w.inputs["Transmission"].default_value = 0.98
    drop.data.materials.append(mat_water)

    # Warm amber key + cool cyan rim lights.
    bpy.ops.object.light_add(type="AREA", location=(2.2, -2.0, 1.6))
    key = bpy.context.active_object
    key.data.energy = 140
    key.data.color = (1.0, 0.72, 0.45)
    key.data.size = 1.8
    key.rotation_euler = (math.radians(58), 0, math.radians(48))

    bpy.ops.object.light_add(type="AREA", location=(-2.0, 1.8, 1.4))
    rim = bpy.context.active_object
    rim.data.energy = 110
    rim.data.color = (0.45, 0.85, 1.0)
    rim.data.size = 1.5
    rim.rotation_euler = (math.radians(65), 0, math.radians(-130))

    # Vertical macro camera.
    bpy.ops.object.camera_add(location=(0.0, -3.1, 0.82))
    cam = bpy.context.active_object
    cam.rotation_euler = (math.radians(78), 0, 0)
    cam.data.lens = 50
    scene.camera = cam

    out_p = Path(args.out).resolve()
    out_p.parent.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(out_p)
    bpy.ops.render.render(write_still=True)
    wall = round(time.time() - t0, 2)
    print("BLENDER_BENCH_RESULT=" + json.dumps({
        "engine": "blender_4_cycles_cpu",
        "samples": args.samples,
        "resolution": f"{scene.render.resolution_x}x{scene.render.resolution_y}",
        "wall_s_per_frame": wall,
        "eta_1050_frames_min": round((wall * 1050) / 60.0, 1),
        "output": str(out_p),
    }))


if __name__ == "__main__":
    main()
