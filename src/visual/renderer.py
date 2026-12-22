#!/usr/bin/env python3
"""Deterministic headless Chromium -> FFmpeg rawvideo H.264 renderer.

Serves repo static files over loopback 127.0.0.1 only (100% offline, zero CDN),
drives window.renderAndPushFrame(i, totalFrames, fps) via Playwright, and pipes
exact 1080x1920 RGBA buffers directly into FFmpeg (libx264, yuv420p, 30fps,
+faststart) with zero temp-image clutter!

Exit: 0 = MP4 rendered, 2 = environment or render error.
"""
from __future__ import annotations

import argparse
import functools
import http.server
import json
import mimetypes
import shutil
import socketserver
import subprocess
import sys
import threading
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
FRAME_BYTES = 1080 * 1920 * 4


def _make_handler(repo_root: Path, work_dir: Path, ffmpeg_stdin, lock: threading.Lock, counter: list[int]):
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
            if self.path.startswith("/frame/"):
                length = int(self.headers.get("Content-Length", "0"))
                if length <= 0:
                    self.send_response(400)
                    self.end_headers()
                    return
                data = self.rfile.read(length)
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


def render_video(
    timing_json: str | Path,
    cues_json: str | Path,
    out_mp4: str | Path,
    fps: int = 30,
    preset: str = "medium",
    crf: int = 18,
    max_frames: int | None = None,
    chrome_path: str | None = None,
    scene_module: str = "src/visual/scenes/leidenfrost_reel.js",
) -> dict:
    if shutil.which("ffmpeg") is None:
        raise RuntimeError("ffmpeg not found on PATH")
    timing_p = Path(timing_json).resolve()
    cues_p = Path(cues_json).resolve()
    work_dir = timing_p.parent
    timing = json.loads(timing_p.read_text(encoding="utf-8"))
    total_dur = float(timing["total_duration_s"])
    total_frames = int(round(total_dur * fps))
    if max_frames is not None:
        total_frames = min(total_frames, int(max_frames))

    out_path = Path(out_mp4).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    ff_cmd = [
        "ffmpeg", "-hide_banner", "-y",
        "-f", "image2pipe", "-vcodec", "mjpeg", "-framerate", str(fps),
        "-i", "pipe:0",
        "-c:v", "libx264", "-preset", preset, "-crf", str(crf),
        "-pix_fmt", "yuv420p", "-r", str(fps), "-movflags", "+faststart",
        str(out_path),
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

    t0 = time.time()
    init_info = {}
    try:
        exe = chrome_path
        if exe is None and Path("/usr/bin/google-chrome").is_file():
            exe = "/usr/bin/google-chrome"
        launch_kwargs = {
            "headless": True,
            "args": ["--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu-sandbox"],
        }
        if exe:
            launch_kwargs["executable_path"] = exe

        with sync_playwright() as p:
            browser = p.chromium.launch(**launch_kwargs)
            page = browser.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
            page.on("pageerror", lambda err: print(f"[pageerror] {err}", file=sys.stderr))
            scene_url = "/" + str(scene_module).lstrip("/")
            url = f"http://127.0.0.1:{port}/src/visual/storyboard_runner.html?scene={scene_url}"
            page.goto(url, wait_until="load")
            init_info = page.evaluate(
                "([tUrl, cUrl]) => window.initScene(tUrl, cUrl)",
                [f"/__work__/{timing_p.name}", f"/__work__/{cues_p.name}"],
            )
            for idx in range(total_frames):
                page.evaluate(
                    "([i, n, f]) => window.renderAndPushFrame(i, n, f)",
                    [idx, total_frames, fps],
                )
                if (idx + 1) % 150 == 0 or idx == total_frames - 1:
                    elapsed = time.time() - t0
                    rate = (idx + 1) / max(0.01, elapsed)
                    print(f"  rendered {idx + 1}/{total_frames} frames ({rate:.1f} fps)", flush=True)
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
        if ff_proc.stdin:
            ff_proc.stdin.close()
        ff_stderr = ff_proc.stderr.read().decode(errors="replace") if ff_proc.stderr else ""
        rc = ff_proc.wait()

    if rc != 0:
        raise RuntimeError(f"ffmpeg encode failed (rc={rc}): {ff_stderr[-600:]}")
    wall_s = round(time.time() - t0, 2)
    return {
        "output": str(out_path),
        "frames_written": counter[0],
        "expected_frames": total_frames,
        "fps": fps,
        "duration_s": round(total_frames / fps, 3),
        "wall_time_s": wall_s,
        "render_fps": round(counter[0] / max(0.01, wall_s), 2),
        "file_size_bytes": out_path.stat().st_size,
        "font_loaded": init_info.get("fontLoaded", False),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Render 1080x1920/30fps H.264 video via headless Chromium -> FFmpeg.")
    ap.add_argument("--timing", required=True, help="path to timing_plan.json")
    ap.add_argument("--cues", required=True, help="path to cues_karaoke.json")
    ap.add_argument("-o", "--output", required=True, help="output MP4 path")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--preset", default="medium")
    ap.add_argument("--crf", type=int, default=18)
    ap.add_argument("--max-frames", type=int, default=None, help="optional cap for quick smoke test")
    ap.add_argument("--metrics-out", default=None)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    try:
        metrics = render_video(
            args.timing, args.cues, args.output,
            fps=args.fps, preset=args.preset, crf=args.crf,
            max_frames=args.max_frames,
        )
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if args.metrics_out:
        Path(args.metrics_out).write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8")
    if args.json:
        print(json.dumps(metrics, ensure_ascii=False, indent=2))
    else:
        print(f"OK: {metrics['output']} ({metrics['frames_written']} frames, "
              f"{metrics['wall_time_s']}s wall, {metrics['render_fps']} fps, "
              f"font_loaded={metrics['font_loaded']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
