"""Blender Cycles hero-shot scene for ice-race-01 (Cinematic Lab, blender track).

Deterministic. v5 beauty gate: CC0 Poly Haven textures/HDRI from assets/
(oak_veneer_01, metal_plate, blue_photo_studio 1k, md5-verified, CC0);
procedural fallback if assets are absent.
Same topic/script/voice timings as flow-nano + godot tracks for fair A/B.
Full 34.44s timeline is keyframed so any hero segment can render/resume;
this track renders HERO segments only (hook / collapse / payoff), never the
whole reel blindly -- CPU Cycles cost is measured per frame and recorded.

Usage (headless):
  blender -b --python build_scene.py -- \
      --frame-start 1 --frame-end 90 --res-pct 50 --samples 16 \
      --outdir frames/<input-hash>/hook
Existing non-empty frame PNGs in outdir are skipped (resume by input hash).
"""
import argparse
import math
import os
import sys
import time

import bpy
from mathutils import Vector

FPS = 30
TOTAL_FRAMES = 1034  # 34.44s shared voice


# ---------------------------------------------------------------- helpers
def clean_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete()
    for block in (bpy.data.meshes, bpy.data.materials, bpy.data.cameras,
                  bpy.data.lights, bpy.data.curves):
        for item in list(block):
            if item.users == 0:
                block.remove(item)


def principled(mat):
    return mat.node_tree.nodes["Principled BSDF"]


def set_input(bsdf, names, value):
    for n in names:
        if n in bsdf.inputs:
            bsdf.inputs[n].default_value = value
            return True
    return False


def make_material(name, base, metallic=0.0, roughness=0.5):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = principled(mat)
    bsdf.inputs["Base Color"].default_value = (*base, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    return mat


def asset_path(name):
    here = os.path.dirname(os.path.abspath(__file__))
    for cand in (os.path.join(here, "assets", name),
                 os.path.join(here, "..", "assets", name)):
        if os.path.isfile(cand):
            return os.path.normpath(cand)
    return None


def img_tex(mat, name, colorspace="sRGB", scale=1.4):
    """Box-projected image texture; None if the CC0 asset is absent."""
    path = asset_path(name)
    if not path:
        return None
    nt = mat.node_tree
    tex = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (scale, scale, scale)
    img = nt.nodes.new("ShaderNodeTexImage")
    img.image = bpy.data.images.load(path)
    img.image.colorspace_settings.name = colorspace
    img.projection = "BOX"
    img.projection_blend = 0.25
    nt.links.new(tex.outputs["Object"], mapping.inputs["Vector"])
    nt.links.new(mapping.outputs["Vector"], img.inputs["Vector"])
    return img


def apply_pbr(mat, prefix, rough_scale=1.0):
    """Wire CC0 diff/rough/normal maps if present. Returns True if used."""
    nt = mat.node_tree
    bsdf = principled(mat)
    diff = img_tex(mat, f"{prefix}_diff_1k.jpg")
    if diff is None:
        return False
    nt.links.new(diff.outputs["Color"], bsdf.inputs["Base Color"])
    rough = img_tex(mat, f"{prefix}_rough_1k.jpg", "Non-Color")
    if rough is not None:
        if rough_scale != 1.0:
            mul = nt.nodes.new("ShaderNodeMath")
            mul.operation = "MULTIPLY"
            mul.inputs[1].default_value = rough_scale
            nt.links.new(rough.outputs["Color"], mul.inputs[0])
            nt.links.new(mul.outputs[0], bsdf.inputs["Roughness"])
        else:
            nt.links.new(rough.outputs["Color"], bsdf.inputs["Roughness"])
    nor = img_tex(mat, f"{prefix}_nor_gl_1k.jpg", "Non-Color")
    if nor is not None:
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = 0.7
        nt.links.new(nor.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    return True


def add_noise_bump(mat, scale, strength, detail=4.0):
    nt = mat.node_tree
    bsdf = principled(mat)
    tex = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = detail
    noise.inputs["Roughness"].default_value = 0.7
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = strength
    bump.inputs["Distance"].default_value = 0.02
    nt.links.new(tex.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return noise


def rounded_box(name, loc, dims, mat, bevel=0.03):
    bpy.ops.mesh.primitive_cube_add(location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.dimensions = dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    mod = obj.modifiers.new("bevel", "BEVEL")
    mod.width = bevel
    mod.segments = 3
    bpy.ops.object.shade_smooth()
    if mat:
        obj.data.materials.append(mat)
    return obj


def key(obj, frame, loc=None, scale=None, rot=None):
    if loc is not None:
        obj.location = loc
        obj.keyframe_insert("location", frame=frame)
    if scale is not None:
        obj.scale = scale
        obj.keyframe_insert("scale", frame=frame)
    if rot is not None:
        obj.rotation_euler = rot
        obj.keyframe_insert("rotation_euler", frame=frame)


def f(frame_seconds):
    return max(1, int(round(frame_seconds * FPS)) + 1)


# ---------------------------------------------------------------- materials
def build_materials():
    mats = {}
    # Brushed aluminium: metallic, anisotropic-ish via stretched noise bump
    # metal_plate CC0 rejected v5 (rusty diamond plate, not aluminium);
    # clean brushed aluminium procedural + HDRI reflections instead.
    metal = make_material("aluminium", (0.78, 0.81, 0.85), metallic=1.0,
                          roughness=0.21)
    set_input(principled(metal), ["Anisotropic"], 0.55)
    noise = add_noise_bump(metal, scale=140.0, strength=0.05, detail=2.0)
    noise.noise_dimensions = "3D"
    mats["metal"] = metal

    # Wood: procedural grain = wave rings distorted by noise, two browns
    wood = make_material("wood", (0.45, 0.29, 0.16), roughness=0.72)
    nt = wood.node_tree
    bsdf = principled(wood)
    tex = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (1.0, 1.0, 1.0)
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "Z"
    wave.inputs["Scale"].default_value = 3.2
    wave.inputs["Distortion"].default_value = 3.0
    wave.inputs["Detail"].default_value = 4.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (0.16, 0.08, 0.03, 1)
    ramp.color_ramp.elements[1].position = 0.75
    ramp.color_ramp.elements[1].color = (0.42, 0.24, 0.10, 1)
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.25
    bump.inputs["Distance"].default_value = 0.015
    nt.links.new(tex.outputs["Object"], mapping.inputs["Vector"])
    nt.links.new(mapping.outputs["Vector"], wave.inputs["Vector"])
    nt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(wave.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    if apply_pbr(wood, "oak_veneer_01"):  # CC0 grain, warmed/darkened
        nt2 = wood.node_tree
        mix = nt2.nodes.new("ShaderNodeMixRGB")
        mix.blend_type = "MULTIPLY"
        mix.inputs[0].default_value = 1.0
        mix.inputs[2].default_value = (0.72, 0.55, 0.38, 1.0)
        link = [l for l in nt2.links
                if l.to_socket.name == "Base Color"][0]
        nt2.links.new(link.from_socket, mix.inputs[1])
        nt2.links.remove(link)
        nt2.links.new(mix.outputs["Color"],
                      principled(wood).inputs["Base Color"])
    mats["wood"] = wood

    # Ice: real transmission (the Cycles hero reason), frosted surface
    # v12: rougher + less transmission + subsurface so the melted slab
    # reads frosty ice, not a glass disc (f760 v11 still).
    # v15: subsurface 0.30 -> 0.08 only: f45 virtually identical to v14b
    # (ice-region mean diff <1/255) -> milkiness is NOT subsurface.
    # v16: roughness 0.17 -> 0.06 only (transmission blur is the suspect).
    # v18 middle ground after v17 overshoot (glassy blue, dark bubble
    # spots): lighter base, transmission 0.92, smaller brighter bubbles,
    # wider roughness variation. v17 redesign: darker blue
    # base (less diffuse milk), transmission 0.95, coat 0.45->0.15, bump
    # 0.14->0.05, noise-driven roughness variation + bubble inclusions
    # parented inside each cube (build_scene) so the interior has detail.
    ice = make_material("ice", (0.68, 0.80, 0.92), roughness=0.06)
    bsdf = principled(ice)
    set_input(bsdf, ["Transmission Weight", "Transmission"], 0.92)
    set_input(bsdf, ["Subsurface Weight"], 0.08)
    set_input(bsdf, ["Subsurface Radius"], (0.35, 0.55, 0.75))
    set_input(bsdf, ["IOR"], 1.31)
    set_input(bsdf, ["Specular IOR Level", "Specular"], 0.6)
    set_input(bsdf, ["Coat Weight", "Clearcoat"], 0.15)
    set_input(bsdf, ["Coat Roughness", "Clearcoat Roughness"], 0.22)
    add_noise_bump(ice, scale=22.0, strength=0.05, detail=4.0)
    int_nt = ice.node_tree
    int_coord = int_nt.nodes.new("ShaderNodeTexCoord")
    int_noise = int_nt.nodes.new("ShaderNodeTexNoise")
    int_noise.inputs["Scale"].default_value = 7.0
    int_noise.inputs["Detail"].default_value = 5.0
    int_ramp = int_nt.nodes.new("ShaderNodeValToRGB")
    int_ramp.color_ramp.elements[0].position = 0.35
    int_ramp.color_ramp.elements[0].color = (0.06, 0.06, 0.06, 1)
    int_ramp.color_ramp.elements[1].position = 0.75
    int_ramp.color_ramp.elements[1].color = (0.28, 0.28, 0.28, 1)
    int_nt.links.new(int_coord.outputs["Object"],
                     int_noise.inputs["Vector"])
    int_nt.links.new(int_noise.outputs["Fac"], int_ramp.inputs["Fac"])
    int_nt.links.new(int_ramp.outputs["Color"], bsdf.inputs["Roughness"])
    mats["ice"] = ice

    # Air-bubble inclusions: bright scatter points inside the ice (v17)
    bubble = make_material("ice_bubble", (0.96, 0.98, 1.0), roughness=0.25)
    bbs = principled(bubble)
    set_input(bbs, ["Emission Color", "Emission"], (0.75, 0.85, 1.0, 1.0))
    set_input(bbs, ["Emission Strength"], 0.35)
    mats["bubble"] = bubble

    # Meltwater: thin glossy transmissive disc
    # v19: f950 v18 melt disc read dark glassy grey (slab crop mean
    # 103/119/133) over the metal; lighter base + less transmission +
    # more roughness so it reads pale meltwater, not a dark lid.
    water = make_material("meltwater", (0.80, 0.90, 0.94), roughness=0.10)
    bsdf = principled(water)
    set_input(bsdf, ["Transmission Weight", "Transmission"], 0.78)
    set_input(bsdf, ["IOR"], 1.333)
    mats["water"] = water

    mats["table"] = make_material("table", (0.035, 0.045, 0.065),
                                  roughness=0.32)
    add_noise_bump(mats["table"], scale=30.0, strength=0.08)

    # Heat particle: warm emissive (non-musical visual only)
    heat = make_material("heat", (1.0, 0.45, 0.12), roughness=0.4)
    bsdf = principled(heat)
    set_input(bsdf, ["Emission Color", "Emission"], (1.0, 0.38, 0.08, 1.0))
    set_input(bsdf, ["Emission Strength"], 2.2)
    mats["heat"] = heat
    return mats


# ---------------------------------------------------------------- scene
def build_scene():
    clean_scene()
    mats = build_materials()
    scene = bpy.context.scene

    # World: dark blue-grey gradient, low strength (studio void)
    world = bpy.data.worlds.new("studio")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.10, 0.16, 0.24, 1.0)
    bg.inputs[1].default_value = 0.85
    hdri = asset_path("blue_photo_studio_1k.hdr")
    if hdri:  # CC0 studio HDRI: real reflections on ice/metal (beauty gate)
        wnt = world.node_tree
        coord = wnt.nodes.new("ShaderNodeTexCoord")
        wmap = wnt.nodes.new("ShaderNodeMapping")
        wmap.inputs["Rotation"].default_value = (0, 0, 0.6)
        env = wnt.nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(hdri)
        wnt.links.new(coord.outputs["Generated"], wmap.inputs["Vector"])
        wnt.links.new(wmap.outputs["Vector"], env.inputs["Vector"])
        wnt.links.new(env.outputs["Color"], bg.inputs[0])
        bg.inputs[1].default_value = 0.55

    # Backdrop: soft studio wall behind subjects
    bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 3.2, 4))
    backdrop = bpy.context.active_object
    backdrop.name = "backdrop"
    backdrop.rotation_euler = (1.5708, 0, 0)
    bd = make_material("backdrop", (0.07, 0.12, 0.19), roughness=0.9)
    bbsdf = principled(bd)
    set_input(bbsdf, ["Emission Color", "Emission"], (0.10, 0.16, 0.24, 1.0))
    set_input(bbsdf, ["Emission Strength"], 0.14)
    # v13: designed negative space - vertical gradient (dark top ->
    # lighter horizon glow behind cubes) instead of flat backdrop band
    # that filled ~40% of f760. Object-coord Z of the rotated plane.
    bnt = bd.node_tree
    btex = bnt.nodes.new("ShaderNodeTexCoord")
    bsep = bnt.nodes.new("ShaderNodeSeparateXYZ")
    bramp = bnt.nodes.new("ShaderNodeValToRGB")
    # v13b: first render showed gradient inverted (light top); swapped.
    bramp.color_ramp.elements[0].position = 0.30
    bramp.color_ramp.elements[0].color = (0.040, 0.065, 0.110, 1)
    bramp.color_ramp.elements[1].position = 0.62
    bramp.color_ramp.elements[1].color = (0.17, 0.25, 0.35, 1)
    bmap = bnt.nodes.new("ShaderNodeMapRange")
    bmap.inputs["From Min"].default_value = -4.5   # local Y ~ world Z-4
    bmap.inputs["From Max"].default_value = 3.5
    bnt.links.new(btex.outputs["Object"], bsep.inputs["Vector"])
    bnt.links.new(bsep.outputs["Y"], bmap.inputs["Value"])
    bnt.links.new(bmap.outputs["Result"], bramp.inputs["Fac"])
    bnt.links.new(bramp.outputs["Color"], bbsdf.inputs["Base Color"])
    backdrop.data.materials.append(bd)

    # Table
    bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, 0))
    table = bpy.context.active_object
    table.name = "table"
    table.data.materials.append(mats["table"])

    # Blocks: metal left, wood right (matches shot sheet / other tracks)
    # v23: taller pedestals 0.62->0.90 fill top void (v22 f45 measured
    # cube top row 309/960=32% void, block bottom 672/960=30% floor).
    block_dims = (1.30, 1.9, 0.90)
    metal = rounded_box("metal_block", (-0.72, 0, 0.45), block_dims,
                        mats["metal"], bevel=0.035)
    wood = rounded_box("wood_block", (0.72, 0, 0.45), block_dims,
                       mats["wood"], bevel=0.035)
    top_z = 0.90

    # Ice cubes (hero subject, >=60% frame width together)
    cube = 0.92
    ice_m = rounded_box("ice_metal", (-0.72, 0, top_z + cube / 2),
                        (cube, cube, cube), mats["ice"], bevel=0.09)
    ice_w = rounded_box("ice_wood", (0.72, 0, top_z + cube / 2),
                        (cube, cube, cube), mats["ice"], bevel=0.09)

    # v17 bubble inclusions inside each cube, parented so they follow the
    # drop-in/melt keyframes. Deterministic placement (seeded arithmetic).
    for parent, px in ((ice_m, -0.72), (ice_w, 0.72)):
        for i in range(48):
            bx = px + (((i * 37 + 11) % 17) - 8) * 0.042
            by = (((i * 53 + 7) % 15) - 7) * 0.045
            bz = top_z + cube / 2 + (((i * 29 + 3) % 17) - 8) * 0.042
            bpy.ops.mesh.primitive_ico_sphere_add(
                radius=0.006 + ((i * 13) % 5) * 0.003, subdivisions=1,
                location=(bx, by, bz))
            bub = bpy.context.active_object
            bub.name = f"bubble_{parent.name}_{i:02d}"
            bub.data.materials.append(mats["bubble"])
            bub.parent = parent
            bub.matrix_parent_inverse = parent.matrix_world.inverted()

    # Puddles (flat discs on block tops, grow with melt)
    puddles = {}
    for name, x in (("puddle_metal", -0.72), ("puddle_wood", 0.72)):
        bpy.ops.mesh.primitive_cylinder_add(
            radius=0.55, depth=0.025, vertices=40,
            location=(x, 0, top_z + 0.013))
        p = bpy.context.active_object
        p.name = name
        p.data.materials.append(mats["water"])
        bpy.ops.object.shade_smooth()
        puddles[name] = p

    # Heat particles rising block -> ice: fast metal, slow wood.
    # Deterministic pseudo-random placement (seeded by index arithmetic).
    particles = []
    for side, x0, count in (("m", -0.72, 0), ("w", 0.72, 0)):  # particles removed v3
        for i in range(count):
            r = 0.028 if side == "m" else 0.022
            bpy.ops.mesh.primitive_ico_sphere_add(
                radius=r, subdivisions=1,
                location=(x0 + ((i * 37) % 11 - 5) * 0.11, -1.02, 0.2))
            p = bpy.context.active_object
            p.name = f"heat_{side}_{i:02d}"
            p.data.materials.append(mats["heat"])
            particles.append((p, side, i))

    # Droplets: meltwater runoff down the metal block front face (late
    # phase). v12: r0.035 drops above the slab read as specks inside the
    # glass (f760 v11); bigger drops on the front face (y=-0.97, block
    # front y=-0.95) read as dripping meltwater against brushed metal.
    droplets = []
    for i in range(6):
        bpy.ops.mesh.primitive_ico_sphere_add(
            radius=0.048, subdivisions=2,
            location=(-0.72 + ((i * 29) % 7 - 3) * 0.15, -0.97, 0.86))
        d = bpy.context.active_object
        d.name = f"drop_{i}"
        d.scale = (0.85, 0.55, 1.5)
        d.data.materials.append(mats["water"])
        droplets.append(d)

    # Lights: key area, cool rim, warm practical fill
    def area(name, loc, energy, size, color, target=(0, 0, 0.8)):
        data = bpy.data.lights.new(name, "AREA")
        data.energy = energy
        data.shape = "RECTANGLE"
        data.size = size
        data.size_y = size * 0.6
        data.color = color
        obj = bpy.data.objects.new(name, data)
        scene.collection.objects.link(obj)
        obj.location = loc
        direction = Vector(target) - Vector(loc)
        obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        return obj

    area("key", (-2.6, -3.4, 4.2), 550, 3.2, (1.0, 0.96, 0.90))
    area("rim", (3.0, 2.6, 3.4), 550, 2.4, (0.55, 0.75, 1.0))
    area("fill", (2.8, -3.0, 1.6), 90, 2.6, (1.0, 0.82, 0.62))

    # Camera + target empty
    cam_data = bpy.data.cameras.new("cam")
    cam_data.lens = 42
    cam = bpy.data.objects.new("cam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    target = bpy.data.objects.new("cam_target", None)
    scene.collection.objects.link(target)
    target.location = (0, 0, 0.72)
    con = cam.constraints.new("TRACK_TO")
    con.target = target
    con.track_axis = "TRACK_NEGATIVE_Z"
    con.up_axis = "UP_Y"

    animate(ice_m, ice_w, puddles, particles, droplets, cam, target, top_z, cube)
    return scene


def animate(ice_m, ice_w, puddles, particles, droplets, cam, target, top_z, cube):
    """Keyframes on the shared voice timeline (seconds -> frames)."""
    rest_z = top_z + cube / 2

    # --- ice drop-in (frame 0 event: cubes already falling, land ~0.35s)
    for ice, x in ((ice_m, -0.72), (ice_w, 0.72)):
        key(ice, f(0.0), loc=(x, 0, rest_z + 0.55), scale=(1, 1, 1))
        key(ice, f(0.32), loc=(x, 0, rest_z))
        key(ice, f(0.42), loc=(x, 0, rest_z - 0.035), scale=(1.06, 1.06, 0.92))
        key(ice, f(0.58), loc=(x, 0, rest_z), scale=(1, 1, 1))

    # --- melt progression: metal collapses by 26.8s, wood survives (~25%)
    # (time, metal_scale_xyz, metal_z_drop, wood_scale, wood_z_drop)
    melt_keys = [
        (4.0,  (1.00, 1.00, 0.985), 0.008, (1.00, 1.00, 1.00), 0.0),
        (10.0, (1.03, 1.03, 0.94), 0.03, (1.00, 1.00, 0.995), 0.003),
        (18.0, (1.08, 1.08, 0.86), 0.07, (1.01, 1.01, 0.98), 0.01),
        (22.4, (1.14, 1.14, 0.74), 0.13, (1.015, 1.015, 0.965), 0.018),
        (26.8, (1.45, 1.45, 0.16), 0.43, (1.03, 1.03, 0.93), 0.035),
        (29.5, (1.55, 1.55, 0.10), 0.46, (1.035, 1.035, 0.915), 0.043),
        (34.44, (1.60, 1.60, 0.08), 0.47, (1.04, 1.04, 0.90), 0.05),
    ]
    for t, ms, mz, ws, wz in melt_keys:
        key(ice_m, f(t), loc=(-0.72, 0, rest_z - mz), scale=ms)
        key(ice_w, f(t), loc=(0.72, 0, rest_z - wz), scale=ws)

    # --- puddles grow in step (metal fast, wood small ring)
    # v10: cap puddle inside block top (1.30 wide); v9 scale 1.95 gave a
    # 2.1-wide glass-disc overhang at collapse/payoff (f760/f950 stills).
    for t, mr, wr in [(0.0, 0.12, 0.10), (4.0, 0.40, 0.18),
                      (10.0, 0.60, 0.26), (18.0, 0.80, 0.34),
                      (22.4, 0.92, 0.40), (26.8, 1.05, 0.46),
                      (34.44, 1.12, 0.50)]:
        key(puddles["puddle_metal"], f(t), scale=(mr, mr * 1.15, 1))
        key(puddles["puddle_wood"], f(t), scale=(wr, wr * 1.15, 1))

    # --- heat particles: loop rise inside block into ice.
    # Metal period 1.1s, wood 3.4s (conduction contrast, visual only).
    for p, side, i in particles:
        period = 1.1 if side == "m" else 3.4
        phase = (i * 0.61803) % 1.0
        x, y = p.location.x, p.location.y
        t = 0.0
        # keyframe loop starts across the whole timeline
        start = -phase * period
        while start < 34.44:
            for frac, z in ((0.0, 0.06), (0.85, top_z + 0.30), (1.0, top_z + 0.42)):
                tt = start + frac * period
                if 0.0 <= tt <= 34.44:
                    s = 0.15 if frac == 1.0 else 1.0
                    key(p, f(tt), loc=(x, y, z), scale=(s, s, s))
            start += period

    # --- droplets: run down metal block front face after 19s, looped
    # v12: from top edge to table (z0.06) hugging face y=-0.97. v23 top_z=0.90.
    for i, d in enumerate(droplets):
        x = d.location.x
        period = 1.9 + (i % 3) * 0.4
        start = 19.0 + (i * 0.43) % period
        key(d, f(0.0), loc=(x, -0.97, top_z - 0.04), scale=(0.001, 0.001, 0.001))
        while start < 34.44:
            key(d, f(start), loc=(x, -0.97, top_z - 0.04), scale=(0.85, 0.55, 1.5))
            key(d, f(min(start + 0.85, 34.44)), loc=(x, -0.97, 0.07),
                scale=(0.95, 0.55, 1.15))
            key(d, f(min(start + 0.98, 34.44)), loc=(x, -0.99, 0.03),
                scale=(1.25, 0.8, 0.35))
            key(d, f(min(start + 1.08, 34.44)), loc=(x, -0.99, 0.03),
                scale=(0.001, 0.001, 0.001))
            start += period

    # --- camera: push-in hook, dolly, orbit-ish, payoff pull-back, loop return
    cam_keys = [
        (0.0, (0.0, -5.35, 2.55)),  # v22 widened: v21 f45 metal block cropped L, wood cube cropped R
        (4.0, (0.0, -5.20, 2.45)),      # hook push-in (v22 widened with t0)
        (6.4, (-1.1, -5.05, 1.9)),      # dolly left (wide/room)
        (10.0, (1.1, -5.05, 1.9)),      # rack/dolly right
        (14.3, (-1.6, -4.15, 1.65)),     # metal macro side
        (17.8, (1.6, -4.15, 1.65)),      # wood macro side
        (19.7, (0.0, -5.20, 1.9)),     # race reset wide
        (22.3, (-0.30, -5.45, 2.45)),   # orbit toward metal (v11 widened; v12 raised; v13 pull-back: metal left edge still cropped at f760)
        (26.8, (-0.15, -5.35, 2.60)),   # collapse rise (v12 raised, puddle tops; v13 pull-back)
        (29.3, (0.9, -4.65, 1.85)),      # survivor pan
        (31.8, (0.0, -5.50, 2.05)),     # payoff v25 widened from v24 -5.20: f950 crop is symmetric (metal slab L + wood block R), x-shift cannot fix both; widen test
        (34.44, (0.0, -5.35, 2.55)),     # loop = frame 0 (v22 widened with t0)
    ]
    for t, loc in cam_keys:
        key(cam, f(t), loc=loc)
    # v21 target dip z0.58; v23 taller pedestals raise subject centre,
    # target z0.72 constant recentres. Constant = loop seam unchanged.
    key(target, f(0.0), loc=(0, 0, 0.72))
    key(target, f(29.3), loc=(0, 0, 0.72))
    key(target, f(31.8), loc=(0, 0, 0.72))
    key(target, f(34.44), loc=(0, 0, 0.72))


# ---------------------------------------------------------------- render
def configure_render(scene, res_pct, samples):
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.12
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2
    scene.cycles.transmission_bounces = 2
    scene.cycles.transparent_max_bounces = 2
    scene.cycles.caustics_reflective = False
    scene.cycles.caustics_refractive = False
    scene.cycles.clamp_indirect = 4.0
    scene.cycles.use_light_tree = True
    scene.render.resolution_x = 1080
    scene.render.resolution_y = 1920
    scene.render.resolution_percentage = res_pct
    scene.render.fps = FPS
    scene.frame_start = 1
    scene.frame_end = TOTAL_FRAMES
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--frame-start", type=int, default=1)
    ap.add_argument("--frame-end", type=int, default=90)
    ap.add_argument("--res-pct", type=int, default=50)
    ap.add_argument("--samples", type=int, default=16)
    ap.add_argument("--outdir", required=True)
    ap.add_argument("--save-blend", default="")
    args = ap.parse_args(argv)

    scene = build_scene()
    configure_render(scene, args.res_pct, args.samples)
    if args.save_blend:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(args.save_blend))

    os.makedirs(args.outdir, exist_ok=True)
    heartbeat = os.path.join(args.outdir, ".heartbeat")
    rendered, skipped = 0, 0
    t_all = time.time()
    for frame in range(args.frame_start, args.frame_end + 1):
        path = os.path.join(args.outdir, f"frame_{frame:04d}.png")
        if os.path.exists(path) and os.path.getsize(path) > 10000:
            skipped += 1
            print(f"SKIP frame {frame} (resume)", flush=True)
            continue
        scene.frame_set(frame)
        scene.render.filepath = path
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        dt = time.time() - t0
        rendered += 1
        print(f"FRAME {frame} {dt:.2f}s", flush=True)
        with open(heartbeat, "w") as fh:
            fh.write(f"{frame} {time.time():.0f}\n")
    print(f"DONE rendered={rendered} skipped={skipped} "
          f"wall={time.time() - t_all:.1f}s", flush=True)


if __name__ == "__main__":
    main()
