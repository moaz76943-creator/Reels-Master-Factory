#!/usr/bin/env python3
"""Headless Chromium WebGL2 3D raymarching/shader engine (100% offline, CPU SwiftShader).

Renders real perspective 3D frames (PBR metals, dielectric refraction, soft shadows,
volumetric steam, micro-dives, 3D cutaways) via GLSL ES 3.00 onto an internal WebGL2
canvas, composites cleanly onto a native 1080x1920 Canvas2D surface with eagerly loaded
CairoLocal typography, and pipes JPEG frames directly to FFmpeg libx264 (yuv420p,
+faststart). Zero CDN, zero paid APIs, zero temp PNG clutter.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import http.server
import json
import mimetypes
import os
import shutil
import socketserver
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any
from urllib.parse import quote

from playwright.sync_api import sync_playwright

_REPO_ROOT = Path(__file__).resolve().parents[3]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from src.visual.engines.base import ROOT, resolve_scene_path  # noqa: E402

DEFAULT_SCENE = "src/visual/scenes/leidenfrost_cinema_3d.js"

WEBGL_LAUNCH_ARGS = [
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--disable-gpu-sandbox",
    "--enable-webgl",
    "--ignore-gpu-blocklist",
    "--use-gl=angle",
    "--use-angle=swiftshader-webgl",
    "--enable-unsafe-swiftshader",
]


def dependency_files(scene_module: str = DEFAULT_SCENE) -> list[Path]:
    return [
        ROOT / "src/visual/webgl_runner.html",
        ROOT / "src/visual/engines/webgl_3d.py",
        ROOT / "assets/fonts/Cairo-Variable.ttf",
        resolve_scene_path(scene_module),
    ]


def _make_handler(repo_root: Path, work_dir: Path, ffmpeg_stdin=None,
                  lock: threading.Lock | None = None, counter: list[int] | None = None):
    class Handler(http.server.SimpleHTTPRequestHandler):
        def log_message(self, format, *args):  # noqa: A002
            pass

        def translate_path(self, path: str) -> str:
            clean = path.split("?", 1)[0].lstrip("/")
            if clean.startswith("__work__/"):
                return str(work_dir / clean[len("__work__/"):])
            return str(repo_root / clean)

        def guess_type(self, path: str) -> str:
            if path.endswith(".js") or path.endswith(".mjs"):
                return "application/javascript"
            if path.endswith(".ttf"):
                return "font/ttf"
            if path.endswith(".glsl"):
                return "text/plain"
            return mimetypes.guess_type(path)[0] or "application/octet-stream"

        def do_POST(self):
            if ffmpeg_stdin is not None and self.path.startswith("/frame/"):
                length = int(self.headers.get("Content-Length", "0"))
                if length <= 0:
                    self.send_response(400)
                    self.end_headers()
                    return
                data = self.rfile.read(length)
                assert lock is not None and counter is not None
                with lock:
                    ffmpeg_stdin.write(data)
                    counter[0] += 1
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b"ok")
                return
            self.send_response(404)
            self.end_headers()

    return Handler


def _chrome_executable(chrome_path: str | None = None) -> str | None:
    if chrome_path:
        return chrome_path
    for cand in ("/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser"):
        if Path(cand).is_file():
            return cand
    return None


def _normalize_scene_url(scene_module: str | Path) -> str:
    s = str(scene_module)
    if s.startswith("/"):
        p = Path(s)
        if p.is_file():
            try:
                return "/" + str(p.resolve().relative_to(ROOT.resolve()))
            except ValueError:
                pass
        return s
    try:
        rel = resolve_scene_path(s).relative_to(ROOT.resolve())
        return "/" + str(rel).replace("\\", "/")
    except ValueError:
        return "/" + s.lstrip("/")


def render_stills(
    times_s: list[float],
    out_dir: str | Path,
    scene_module: str = DEFAULT_SCENE,
    timing_json: str | Path | None = None,
    cues_json: str | Path | None = None,
    spec_json: str | Path | None = None,
    scene_variant: str = "full_v2",
    render_scale: float = 0.667,
    total_duration_s: float = 35.0,
    prefix: str = "still",
    chrome_path: str | None = None,
) -> dict[str, Any]:
    """Capture crisp 1080x1920 PNG keyframes before any full render (never blind-render!)."""
    out_p = Path(out_dir).resolve()
    out_p.mkdir(parents=True, exist_ok=True)
    work_dir = Path(timing_json).resolve().parent if timing_json else out_p
    t_url = f"/__work__/{Path(timing_json).name}" if timing_json else ""
    c_url = f"/__work__/{Path(cues_json).name}" if cues_json else ""
    s_url = ""
    if spec_json:
        sp = Path(spec_json).resolve()
        try:
            s_url = "/" + str(sp.relative_to(ROOT.resolve()))
        except ValueError:
            s_url = f"/__work__/{sp.name}"

    handler_cls = _make_handler(ROOT, work_dir)
    socketserver.TCPServer.allow_reuse_address = True
    server = socketserver.TCPServer(("127.0.0.1", 0), handler_cls)
    port = server.server_address[1]
    srv_thread = threading.Thread(target=server.serve_forever, daemon=True)
    srv_thread.start()

    errors: list[str] = []
    saved: list[str] = []
    t0 = time.time()
    init_info: dict[str, Any] = {}
    try:
        exe = _chrome_executable(chrome_path)
        launch_kwargs: dict[str, Any] = {"headless": True, "args": WEBGL_LAUNCH_ARGS}
        if exe:
            launch_kwargs["executable_path"] = exe

        with sync_playwright() as p:
            browser = p.chromium.launch(**launch_kwargs)
            page = browser.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
            page.on("pageerror", lambda err: errors.append(str(err)))
            scene_url = _normalize_scene_url(scene_module)
            url = (
                f"http://127.0.0.1:{port}/src/visual/webgl_runner.html"
                f"?scene={quote(scene_url)}&variant={quote(scene_variant)}&scale={render_scale}"
            )
            page.goto(url, wait_until="load")
            init_info = page.evaluate(
                "([tUrl, cUrl, sUrl, opts]) => window.initScene(tUrl, cUrl, sUrl, opts)",
                [t_url, c_url, s_url, {"variant": scene_variant, "scale": render_scale, "totalDurationS": total_duration_s}],
            )
            if errors:
                raise RuntimeError(f"WebGL2 pageerror: {errors[0]}")
            for idx, ts in enumerate(times_s):
                page.evaluate(
                    "([t, dur]) => window.renderFrameAtTime(t, dur)",
                    [float(ts), float(init_info.get("totalDurationS") or total_duration_s)],
                )
                out_file = out_p / f"{prefix}_{idx:02d}_t{ts:05.2f}s.png"
                page.screenshot(path=str(out_file), type="png")
                saved.append(str(out_file))
            browser.close()
    finally:
        server.shutdown()
        server.server_close()

    if errors:
        raise RuntimeError(f"WebGL2 pageerror(s): {errors}")
    return {
        "engine": "webgl_3d",
        "scene_variant": scene_variant,
        "render_scale": render_scale,
        "stills": saved,
        "wall_time_s": round(time.time() - t0, 2),
        "font_loaded": init_info.get("fontLoaded", False),
        "webgl_renderer": init_info.get("webglRenderer", ""),
        "cairo_width_px": init_info.get("cairoWidthPx"),
        "noto_width_px": init_info.get("notoWidthPx"),
    }


def _render_chunk(
    frame_start: int,
    frame_end: int,
    total_frames: int,
    work_dir: Path,
    t_url: str,
    c_url: str,
    s_url: str,
    out_mp4: Path,
    scene_module: str,
    scene_variant: str,
    render_scale: float,
    total_dur: float,
    fps: int,
    preset: str,
    crf: int,
    start_time_s: float,
    chrome_path: str | None = None,
    label: str = "",
) -> dict[str, Any]:
    ff_cmd = [
        "ffmpeg", "-hide_banner", "-y",
        "-f", "image2pipe", "-vcodec", "mjpeg", "-framerate", str(fps),
        "-i", "pipe:0",
        "-c:v", "libx264", "-preset", preset, "-crf", str(crf),
        "-pix_fmt", "yuv420p", "-r", str(fps),
        "-video_track_timescale", "30000",
        "-movflags", "+faststart",
        str(out_mp4),
    ]
    ff_proc = subprocess.Popen(ff_cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    assert ff_proc.stdin is not None

    lock = threading.Lock()
    counter = [0]
    handler_cls = _make_handler(ROOT, work_dir, ff_proc.stdin, lock, counter)
    socketserver.TCPServer.allow_reuse_address = True
    server = socketserver.TCPServer(("127.0.0.1", 0), handler_cls)
    port = server.server_address[1]
    srv_thread = threading.Thread(target=server.serve_forever, daemon=True)
    srv_thread.start()

    errors: list[str] = []
    t0 = time.time()
    init_info: dict[str, Any] = {}
    prefix_lbl = f" {label}" if label else ""
    try:
        exe = _chrome_executable(chrome_path)
        launch_kwargs: dict[str, Any] = {"headless": True, "args": WEBGL_LAUNCH_ARGS}
        if exe:
            launch_kwargs["executable_path"] = exe

        with sync_playwright() as p:
            browser = p.chromium.launch(**launch_kwargs)
            page = browser.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
            page.on("pageerror", lambda err: (errors.append(str(err)), print(f"[pageerror{prefix_lbl}] {err}", file=sys.stderr)))
            scene_url = _normalize_scene_url(scene_module)
            url = (
                f"http://127.0.0.1:{port}/src/visual/webgl_runner.html"
                f"?scene={quote(scene_url)}&variant={quote(scene_variant)}&scale={render_scale}"
            )
            page.goto(url, wait_until="load")
            init_info = page.evaluate(
                "([tUrl, cUrl, sUrl, opts]) => window.initScene(tUrl, cUrl, sUrl, opts)",
                [t_url, c_url, s_url, {"variant": scene_variant, "scale": render_scale, "totalDurationS": total_dur}],
            )
            if errors:
                raise RuntimeError(f"WebGL2 init error: {errors[0]}")
            if not init_info.get("fontLoaded"):
                raise RuntimeError("CairoLocal font failed to load before Frame 0")

            chunk_len = frame_end - frame_start
            for local_i, idx in enumerate(range(frame_start, frame_end)):
                page.evaluate(
                    "([i, n, f, st]) => window.renderAndPushFrame(i, n, f, st)",
                    [idx, total_frames, fps, float(start_time_s)],
                )
                if errors:
                    raise RuntimeError(f"WebGL2 render error at frame {idx}: {errors[0]}")
                if (local_i + 1) % 60 == 0 or local_i == chunk_len - 1:
                    elapsed = time.time() - t0
                    rate = (local_i + 1) / max(0.01, elapsed)
                    print(f"  [webgl_3d:{scene_variant}{prefix_lbl}] {local_i + 1}/{chunk_len} frames ({rate:.2f} fps)", flush=True)
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
        if ff_proc.stdin:
            ff_proc.stdin.close()
        ff_stderr = ff_proc.stderr.read().decode(errors="replace") if ff_proc.stderr else ""
        rc = ff_proc.wait()

    if rc != 0:
        raise RuntimeError(f"ffmpeg encode failed{prefix_lbl} (rc={rc}): {ff_stderr[-600:]}")
    return {"frames_written": counter[0], "init_info": init_info, "wall_time_s": time.time() - t0}


def render_video(
    timing_json: str | Path | None,
    cues_json: str | Path | None,
    out_mp4: str | Path,
    scene_module: str = DEFAULT_SCENE,
    spec_json: str | Path | None = None,
    scene_variant: str = "full_v2",
    render_scale: float = 0.667,
    fps: int = 30,
    preset: str = "medium",
    crf: int = 18,
    max_frames: int | None = None,
    start_time_s: float = 0.0,
    duration_s: float | None = None,
    chrome_path: str | None = None,
    workers: int = 2,
) -> dict[str, Any]:
    if shutil.which("ffmpeg") is None:
        raise RuntimeError("ffmpeg not found on PATH")

    timing_p = Path(timing_json).resolve() if timing_json else None
    cues_p = Path(cues_json).resolve() if cues_json else None
    out_path = Path(out_mp4).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    work_dir = timing_p.parent if timing_p else out_path.parent

    total_dur = float(duration_s) if duration_s is not None else 6.0
    if timing_p and timing_p.is_file() and duration_s is None:
        timing = json.loads(timing_p.read_text(encoding="utf-8"))
        total_dur = float(timing["total_duration_s"])

    total_frames = max(1, int(round(total_dur * fps)))
    if max_frames is not None:
        total_frames = min(total_frames, int(max_frames))

    t_url = f"/__work__/{timing_p.name}" if timing_p and timing_p.is_file() else ""
    c_url = f"/__work__/{cues_p.name}" if cues_p and cues_p.is_file() else ""
    s_url = ""
    if spec_json:
        sp = Path(spec_json).resolve()
        try:
            s_url = "/" + str(sp.relative_to(ROOT.resolve()))
        except ValueError:
            s_url = f"/__work__/{sp.name}"

    eff_workers = 1
    if int(workers) > 1 and total_frames >= 120 and (os.cpu_count() or 1) >= 2:
        eff_workers = min(int(workers), 4)

    t0 = time.time()
    if eff_workers == 1:
        res = _render_chunk(
            0, total_frames, total_frames, work_dir, t_url, c_url, s_url, out_path,
            scene_module, scene_variant, render_scale, total_dur, fps, preset, crf,
            start_time_s, chrome_path=chrome_path,
        )
        frames_written = res["frames_written"]
        init_info = res["init_info"]
    else:
        chunk_dir = out_path.parent / f"._{out_path.stem}_chunks"
        if chunk_dir.exists():
            shutil.rmtree(chunk_dir)
        chunk_dir.mkdir(parents=True, exist_ok=True)
        try:
            chunk_paths: list[Path] = []
            ranges: list[tuple[int, int, int, Path]] = []
            base = total_frames // eff_workers
            rem = total_frames % eff_workers
            cur = 0
            for wi in range(eff_workers):
                size = base + (1 if wi < rem else 0)
                end = cur + size
                cp = chunk_dir / f"chunk_{wi:02d}.mp4"
                chunk_paths.append(cp)
                ranges.append((wi, cur, end, cp))
                cur = end

            with concurrent.futures.ThreadPoolExecutor(max_workers=eff_workers) as pool:
                futs = [
                    pool.submit(
                        _render_chunk,
                        fs, fe, total_frames, work_dir, t_url, c_url, s_url, cp,
                        scene_module, scene_variant, render_scale, total_dur, fps, preset, crf,
                        start_time_s, chrome_path, f"w{wi + 1}/{eff_workers}",
                    )
                    for wi, fs, fe, cp in ranges
                ]
                results = [f.result() for f in futs]

            frames_written = sum(r["frames_written"] for r in results)
            init_info = results[0]["init_info"]
            list_txt = chunk_dir / "concat_list.txt"
            list_txt.write_text(
                "\n".join(f"file '{cp.resolve().as_posix()}'" for cp in chunk_paths) + "\n",
                encoding="utf-8",
            )
            cat_proc = subprocess.run(
                [
                    "ffmpeg", "-hide_banner", "-y",
                    "-f", "concat", "-safe", "0", "-i", str(list_txt),
                    "-c", "copy", "-movflags", "+faststart",
                    str(out_path),
                ],
                capture_output=True, text=True,
            )
            if cat_proc.returncode != 0:
                raise RuntimeError(f"ffmpeg concat failed: {cat_proc.stderr[-600:]}")
        finally:
            if chunk_dir.exists():
                shutil.rmtree(chunk_dir, ignore_errors=True)

    wall_s = round(time.time() - t0, 2)
    return {
        "engine": "webgl_3d",
        "scene_module": scene_module,
        "scene_variant": scene_variant,
        "render_scale": render_scale,
        "workers": eff_workers,
        "webgl_renderer": init_info.get("webglRenderer", ""),
        "gl_width": init_info.get("glWidth"),
        "gl_height": init_info.get("glHeight"),
        "output": str(out_path),
        "frames_written": frames_written,
        "expected_frames": total_frames,
        "fps": fps,
        "duration_s": round(total_frames / fps, 3),
        "wall_time_s": wall_s,
        "render_fps": round(frames_written / max(0.01, wall_s), 2),
        "file_size_bytes": out_path.stat().st_size,
        "font_loaded": init_info.get("fontLoaded", False),
        "cairo_width_px": init_info.get("cairoWidthPx"),
        "noto_width_px": init_info.get("notoWidthPx"),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Render WebGL2 3D video or keyframe stills offline on CPU.")
    ap.add_argument("--scene", default=DEFAULT_SCENE)
    ap.add_argument("--variant", default="full_v2")
    ap.add_argument("--scale", type=float, default=0.667)
    ap.add_argument("--timing", default=None)
    ap.add_argument("--cues", default=None)
    ap.add_argument("--spec", default=None)
    ap.add_argument("--duration", type=float, default=None)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--preset", default="medium")
    ap.add_argument("--crf", type=int, default=18)
    ap.add_argument("--workers", type=int, default=2, help="parallel Chromium render workers (1..4)")
    ap.add_argument("--max-frames", type=int, default=None)
    ap.add_argument("--stills", default=None, help="comma-separated seconds for PNG stills")
    ap.add_argument("--prefix", default="still")
    ap.add_argument("-o", "--output", required=True, help="output MP4 path or stills directory")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    try:
        if args.stills:
            ts = [float(x) for x in args.stills.split(",") if x.strip()]
            res = render_stills(
                ts, args.output, scene_module=args.scene,
                timing_json=args.timing, cues_json=args.cues, spec_json=args.spec,
                scene_variant=args.variant, render_scale=args.scale,
                total_duration_s=args.duration or 35.0, prefix=args.prefix,
            )
        else:
            res = render_video(
                args.timing, args.cues, args.output, scene_module=args.scene,
                spec_json=args.spec, scene_variant=args.variant, render_scale=args.scale,
                fps=args.fps, preset=args.preset, crf=args.crf,
                max_frames=args.max_frames, duration_s=args.duration, workers=args.workers,
            )
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(json.dumps(res, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
