#!/usr/bin/env python3
"""Headless Chromium Three.js PBR Studio engine (100% offline, CPU SwiftShader).

Renders real beveled 3D meshes, InstancedMesh particle/pillar systems, PBR studio
materials with PMREM RoomEnvironment reflections, ACESFilmic tone mapping, and crisp
native 1080x1920 CairoLocal Arabic typography overlays. Zero CDN, zero paid APIs.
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

DEFAULT_SCENE = "src/visual/templates/t01_cutaway_machine.js"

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
        ROOT / "src/visual/threejs_runner.html",
        ROOT / "src/visual/threejs_kit.js",
        ROOT / "src/visual/engines/threejs_studio.py",
        ROOT / "assets/vendor/three/three.module.js",
        ROOT / "assets/vendor/three/three.core.js",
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


def _normalize_url(path_val: str | Path | None) -> str:
    if not path_val:
        return ""
    p = Path(path_val).resolve()
    try:
        return "/" + str(p.relative_to(ROOT.resolve()))
    except ValueError:
        return f"/__work__/{p.name}"


def _prepare_work_copy(work_dir: Path, path_val: str | Path | None) -> str:
    if not path_val:
        return ""
    p = Path(path_val).resolve()
    try:
        return "/" + str(p.relative_to(ROOT.resolve()))
    except ValueError:
        dst = work_dir / p.name
        if p.is_file() and p != dst:
            shutil.copy2(p, dst)
        return f"/__work__/{p.name}"


def _start_server(work_dir: Path, ffmpeg_stdin=None, lock=None, counter=None):
    handler = _make_handler(ROOT, work_dir, ffmpeg_stdin, lock, counter)
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", 0), handler)
    httpd.daemon_threads = True
    port = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    return httpd, port


def render_stills(
    timestamps_s: list[float],
    out_dir: str | Path,
    scene_module: str = DEFAULT_SCENE,
    timing_json: str | Path | None = None,
    cues_json: str | Path | None = None,
    spec_json: str | Path | None = None,
    blueprint_json: str | Path | None = None,
    scene_variant: str = "default",
    render_scale: float = 0.667,
    total_duration_s: float = 34.0,
    prefix: str = "still",
    chrome_path: str | None = None,
) -> dict[str, Any]:
    out_p = Path(out_dir).resolve()
    out_p.mkdir(parents=True, exist_ok=True)
    scene_url = _normalize_url(resolve_scene_path(scene_module))
    t_url = _prepare_work_copy(out_p, timing_json)
    c_url = _prepare_work_copy(out_p, cues_json)
    s_url = _prepare_work_copy(out_p, spec_json)
    b_url = _prepare_work_copy(out_p, blueprint_json)

    httpd, port = _start_server(out_p)
    saved: list[str] = []
    t0 = time.time()
    try:
        with sync_playwright() as p:
            exe = _chrome_executable(chrome_path)
            browser = p.chromium.launch(headless=True, executable_path=exe, args=WEBGL_LAUNCH_ARGS)
            page = browser.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
            page.on("pageerror", lambda err: print(f"[threejs-pageerror] {err}", file=sys.stderr, flush=True))
            url = (
                f"http://127.0.0.1:{port}/src/visual/threejs_runner.html"
                f"?scene={quote(scene_url)}&variant={quote(scene_variant)}&scale={render_scale}"
            )
            page.goto(url, wait_until="domcontentloaded", timeout=30000)
            init_info = page.evaluate(
                "([t, c, s, opts]) => window.initScene(t, c, s, opts)",
                [t_url, c_url, s_url, {
                    "variant": scene_variant,
                    "scale": render_scale,
                    "totalDurationS": total_duration_s,
                    "blueprintUrl": b_url,
                }],
            )
            stage_el = page.locator("#stage")
            dur = float(init_info.get("totalDurationS") or total_duration_s)
            for idx, ts in enumerate(timestamps_s):
                page.evaluate("([t, d]) => window.renderFrameAtTime(t, d)", [float(ts), dur])
                png_path = out_p / f"{prefix}_{idx:02d}_{ts:05.2f}s.png"
                stage_el.screenshot(path=str(png_path))
                saved.append(str(png_path))
            browser.close()
    finally:
        httpd.shutdown()
        httpd.server_close()

    return {
        "engine": "threejs_studio",
        "scene_module": scene_module,
        "font_loaded": init_info.get("fontLoaded", False),
        "cairo_width_px": init_info.get("cairoWidthPx"),
        "noto_width_px": init_info.get("notoWidthPx"),
        "gl_width": init_info.get("glWidth"),
        "gl_height": init_info.get("glHeight"),
        "stills": saved,
        "wall_time_s": round(time.time() - t0, 2),
    }


def _render_chunk(
    frame_start: int,
    frame_end: int,
    total_frames: int,
    work_dir: Path,
    t_url: str,
    c_url: str,
    s_url: str,
    b_url: str,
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
    worker_label: str = "",
) -> dict[str, Any]:
    ff_cmd = [
        "ffmpeg", "-hide_banner", "-y",
        "-f", "image2pipe", "-vcodec", "mjpeg", "-r", str(fps), "-i", "-",
        "-an", "-c:v", "libx264", "-preset", preset, "-crf", str(crf),
        "-pix_fmt", "yuv420p", "-r", str(fps), "-video_track_timescale", "30000",
        "-movflags", "+faststart", str(out_mp4),
    ]
    ff = subprocess.Popen(ff_cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    assert ff.stdin is not None
    lock = threading.Lock()
    counter = [0]
    httpd, port = _start_server(work_dir, ff.stdin, lock, counter)
    scene_url = _normalize_url(resolve_scene_path(scene_module))
    tag = f"[threejs:{worker_label}]" if worker_label else "[threejs]"
    t_chunk = time.time()
    try:
        with sync_playwright() as p:
            exe = _chrome_executable(chrome_path)
            browser = p.chromium.launch(headless=True, executable_path=exe, args=WEBGL_LAUNCH_ARGS)
            page = browser.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
            page.on("pageerror", lambda err: print(f"{tag} pageerror: {err}", file=sys.stderr, flush=True))
            url = (
                f"http://127.0.0.1:{port}/src/visual/threejs_runner.html"
                f"?scene={quote(scene_url)}&variant={quote(scene_variant)}&scale={render_scale}"
            )
            page.goto(url, wait_until="domcontentloaded", timeout=30000)
            init_info = page.evaluate(
                "([t, c, s, opts]) => window.initScene(t, c, s, opts)",
                [t_url, c_url, s_url, {
                    "variant": scene_variant,
                    "scale": render_scale,
                    "totalDurationS": total_dur,
                    "blueprintUrl": b_url,
                }],
            )
            for idx in range(frame_start, frame_end):
                page.evaluate(
                    "([i, tot, f, st]) => window.renderAndPushFrame(i, tot, f, st)",
                    [idx, total_frames, fps, start_time_s],
                )
                done_local = idx - frame_start + 1
                if done_local % 60 == 0 or idx == frame_end - 1:
                    elapsed = max(0.01, time.time() - t_chunk)
                    print(f"  {tag} {done_local}/{frame_end - frame_start} ({done_local / elapsed:.2f} fps)", flush=True)
            browser.close()
    finally:
        httpd.shutdown()
        httpd.server_close()
        try:
            ff.stdin.close()
        except OSError:
            pass
    err_bytes = ff.stderr.read() if ff.stderr is not None else b""
    if ff.stderr is not None:
        ff.stderr.close()
    rc = ff.wait()
    if rc != 0:
        raise RuntimeError(f"ffmpeg failed (rc={rc}): {err_bytes.decode(errors='ignore')[-500:]}")
    return {"frames_written": counter[0], "init_info": init_info}


def render_video(
    timing_json: str | Path | None,
    cues_json: str | Path | None,
    out_mp4: str | Path,
    scene_module: str = DEFAULT_SCENE,
    spec_json: str | Path | None = None,
    blueprint_json: str | Path | None = None,
    scene_variant: str = "default",
    render_scale: float = 0.667,
    fps: int = 30,
    preset: str = "medium",
    crf: int = 18,
    max_frames: int | None = None,
    start_time_s: float = 0.0,
    duration_s: float | None = None,
    workers: int = 2,
    chrome_path: str | None = None,
) -> dict[str, Any]:
    out_path = Path(out_mp4).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    work_dir = out_path.parent

    if timing_json and Path(timing_json).is_file():
        t_data = json.loads(Path(timing_json).read_text(encoding="utf-8"))
        total_dur = float(duration_s or t_data.get("total_duration_s", 34.0))
    else:
        total_dur = float(duration_s or 34.0)

    total_frames = int(round(total_dur * fps))
    if max_frames is not None:
        total_frames = min(total_frames, int(max_frames))

    t_url = _prepare_work_copy(work_dir, timing_json)
    c_url = _prepare_work_copy(work_dir, cues_json)
    s_url = _prepare_work_copy(work_dir, spec_json)
    b_url = _prepare_work_copy(work_dir, blueprint_json)

    eff_workers = 1
    if int(workers) > 1 and total_frames >= 90 and (os.cpu_count() or 1) >= 2:
        eff_workers = min(int(workers), 4)

    t0 = time.time()
    if eff_workers == 1:
        res = _render_chunk(
            0, total_frames, total_frames, work_dir, t_url, c_url, s_url, b_url, out_path,
            scene_module, scene_variant, render_scale, total_dur, fps, preset, crf,
            start_time_s, chrome_path=chrome_path,
        )
        frames_written = res["frames_written"]
        init_info = res["init_info"]
    else:
        chunk_dir = out_path.parent / f"._{out_path.stem}_3js_chunks"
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
                        fs, fe, total_frames, work_dir, t_url, c_url, s_url, b_url, cp,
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
                    "-c", "copy", "-movflags", "+faststart", str(out_path),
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
        "engine": "threejs_studio",
        "scene_module": scene_module,
        "scene_variant": scene_variant,
        "render_scale": render_scale,
        "workers": eff_workers,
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
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Render Three.js PBR Studio video or keyframe stills offline on CPU.")
    ap.add_argument("--scene", default=DEFAULT_SCENE)
    ap.add_argument("--variant", default="default")
    ap.add_argument("--scale", type=float, default=0.667)
    ap.add_argument("--timing", default=None)
    ap.add_argument("--cues", default=None)
    ap.add_argument("--spec", default=None)
    ap.add_argument("--blueprint", default=None)
    ap.add_argument("--duration", type=float, default=None)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--preset", default="medium")
    ap.add_argument("--crf", type=int, default=18)
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--max-frames", type=int, default=None)
    ap.add_argument("--stills", default=None)
    ap.add_argument("--prefix", default="still")
    ap.add_argument("-o", "--output", required=True)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    try:
        if args.stills:
            ts = [float(x) for x in args.stills.split(",") if x.strip()]
            res = render_stills(
                ts, args.output, scene_module=args.scene,
                timing_json=args.timing, cues_json=args.cues, spec_json=args.spec,
                blueprint_json=args.blueprint, scene_variant=args.variant,
                render_scale=args.scale, total_duration_s=args.duration or 34.0,
                prefix=args.prefix,
            )
        else:
            res = render_video(
                args.timing, args.cues, args.output, scene_module=args.scene,
                spec_json=args.spec, blueprint_json=args.blueprint,
                scene_variant=args.variant, render_scale=args.scale,
                fps=args.fps, preset=args.preset, crf=args.crf,
                max_frames=args.max_frames, duration_s=args.duration, workers=args.workers,
            )
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(res, ensure_ascii=False, indent=2 if args.json else None))
    return 0


if __name__ == "__main__":
    sys.exit(main())
