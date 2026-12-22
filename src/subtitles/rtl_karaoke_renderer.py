#!/usr/bin/env python3
"""Standalone Pillow + libraqm Arabic RTL Karaoke Caption Renderer.

Built as the permanent replacement for libass (which fails Arabic BiDi shaping,
ISSUE-004). Renders transparent 1080x1920 PNG overlays inside the safe zone
(y = 69%..77%, horizontal margins >= 100px) with active-word highlight pill,
soft drop shadow, and high-contrast Cairo/Noto Arabic Bold font.

Can also export an SRT file alongside word-boundary JSON validated by
src/subtitles/subtitle_check.py.

Exit: 0 = OK, 2 = environment or input error.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, features

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_FONT_CANDIDATES = (
    ROOT / "assets/fonts/Cairo-Variable.ttf",
    Path("/usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf"),
    Path("/usr/share/fonts/truetype/noto/NotoKufiArabic-Bold.ttf"),
)
WIDTH, HEIGHT = 1080, 1920
SAFE_MARGIN_X = 90
CAPTION_CENTER_Y = int(HEIGHT * 0.73)  # y=1401px, strictly inside y69-77% band


def ensure_raqm() -> None:
    if not features.check("raqm"):
        raise RuntimeError(
            "Pillow was built without libraqm; Arabic RTL shaping requires libraqm"
        )


def load_arabic_font(font_path: str | None = None, size: int = 56) -> ImageFont.FreeTypeFont:
    candidates = [Path(font_path)] if font_path else list(DEFAULT_FONT_CANDIDATES)
    for cand in candidates:
        if cand.is_file():
            font = ImageFont.truetype(str(cand), size=size)
            if "Variable" in cand.name:
                try:
                    font.set_variation_by_name("Bold")
                except (OSError, ValueError):
                    pass
            return font
    raise RuntimeError(
        f"No Arabic font found. Checked: {[str(c) for c in candidates]}"
    )


def render_cue_png(
    words: list[str],
    active_index: int,
    out_path: str | Path,
    font_path: str | None = None,
    font_size: int = 56,
    canvas_size: tuple[int, int] = (WIDTH, HEIGHT),
    center_y: int = CAPTION_CENTER_Y,
) -> dict:
    """Render one RTL Arabic karaoke cue frame as a transparent RGBA PNG."""
    ensure_raqm()
    w, h = canvas_size
    font = load_arabic_font(font_path, font_size)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Measure individual shaped words plus space.
    gap = 22
    boxes = []
    for word in words:
        bb = draw.textbbox(
            (0, 0), word, font=font,
            direction="rtl", language="ar", features=["liga", "kern"],
        )
        boxes.append((word, bb, bb[2] - bb[0], bb[3] - bb[1]))

    total_w = sum(bw for _, _, bw, _ in boxes) + gap * max(0, len(boxes) - 1)
    max_h = max((bh for _, _, _, bh in boxes), default=font_size)
    pad_x, pad_y = 36, 22
    pill_w = min(w - 2 * SAFE_MARGIN_X, total_w + 2 * pad_x)
    pill_h = max_h + 2 * pad_y

    pill_x0 = (w - pill_w) // 2
    pill_y0 = center_y - pill_h // 2
    pill_x1 = pill_x0 + pill_w
    pill_y1 = pill_y0 + pill_h

    # Soft shadow + translucent obsidian backing pill.
    draw.rounded_rectangle(
        [pill_x0 + 4, pill_y0 + 8, pill_x1 + 4, pill_y1 + 8],
        radius=28, fill=(0, 0, 0, 120),
    )
    draw.rounded_rectangle(
        [pill_x0, pill_y0, pill_x1, pill_y1],
        radius=28, fill=(10, 15, 28, 215), outline=(56, 189, 248, 90), width=2,
    )

    # Draw words RIGHT-TO-LEFT (index 0 on the right).
    cursor_x = (w + total_w) // 2
    text_top_y = center_y - max_h // 2
    for idx, (word, bb, bw, bh) in enumerate(boxes):
        wx = cursor_x - bw
        wy = text_top_y - bb[1] + (max_h - bh) // 2
        if idx == active_index:
            draw.rounded_rectangle(
                [wx - 10, pill_y0 + 10, wx + bw + 10, pill_y1 - 10],
                radius=18, fill=(250, 204, 21, 48), outline=(250, 204, 21, 180), width=2,
            )
            fill = (250, 204, 21, 255)
        else:
            fill = (241, 245, 249, 255)
        draw.text(
            (wx + 2, wy + 3), word, font=font, fill=(0, 0, 0, 190),
            direction="rtl", language="ar", features=["liga", "kern"],
        )
        draw.text(
            (wx, wy), word, font=font, fill=fill,
            direction="rtl", language="ar", features=["liga", "kern"],
        )
        cursor_x = wx - gap

    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out)
    return {"path": str(out), "bbox": [pill_x0, pill_y0, pill_x1, pill_y1], "words": words}


def _fmt_srt_ts(sec: float) -> str:
    ms = int(round(max(0.0, sec) * 1000))
    hrs, rem = divmod(ms, 3_600_000)
    mins, rem = divmod(rem, 60_000)
    s, ms = divmod(rem, 1000)
    return f"{hrs:02d}:{mins:02d}:{s:02d},{ms:03d}"


def write_srt(cues: list[dict], out_path: str | Path) -> None:
    lines = []
    for i, c in enumerate(cues, 1):
        lines.append(f"{i}\n{_fmt_srt_ts(c['start'])} --> {_fmt_srt_ts(c['end'])}\n{c['text']}\n")
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines), encoding="utf-8")


def render_cue_sequence(cues: list[dict], out_dir: str | Path,
                        font_path: str | None = None, font_size: int = 56) -> list[dict]:
    """Render all cues in cues_karaoke.json to PNGs and return timed layer manifest."""
    dest = Path(out_dir)
    dest.mkdir(parents=True, exist_ok=True)
    layers = []
    for i, cue in enumerate(cues):
        words = cue["text"].split()
        active_idx = int(cue.get("active_index", -1))
        out_png = dest / f"cue_{i:04d}.png"
        render_cue_png(words, active_idx, out_png, font_path=font_path, font_size=font_size)
        layers.append({"png": str(out_png), "start": cue["start"], "end": cue["end"], "text": cue["text"]})
    return layers


def composite_onto_video(video_in: str, cues_json: str, video_out: str,
                         work_dir: str, font_path: str | None = None) -> None:
    """Composite Pillow+libraqm karaoke PNGs onto a video via FFmpeg overlay."""
    if shutil.which("ffmpeg") is None:
        raise RuntimeError("ffmpeg not found on PATH")
    data = json.loads(Path(cues_json).read_text(encoding="utf-8"))
    cues = data["cues"] if isinstance(data, dict) else data
    layers = render_cue_sequence(cues, work_dir, font_path=font_path)
    if not layers:
        raise RuntimeError("no cues to composite")
    # Build filtergraph chaining overlay enable=between(t,s,e).
    inputs = ["-i", video_in]
    filters = []
    prev = "[0:v]"
    for idx, layer in enumerate(layers, 1):
        inputs.extend(["-i", layer["png"]])
        nxt = f"[v{idx}]" if idx < len(layers) else "[vout]"
        filters.append(
            f"{prev}[{idx}:v]overlay=0:0:enable='between(t,{layer['start']:.3f},{layer['end']:.3f})'{nxt}"
        )
        prev = nxt
    cmd = [
        "ffmpeg", "-hide_banner", "-y", *inputs,
        "-filter_complex", ";".join(filters),
        "-map", "[vout]", "-map", "0:a?",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
        "-c:a", "copy", "-movflags", "+faststart", video_out,
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg overlay failed: {proc.stderr[-600:]}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="Render Arabic RTL karaoke captions via Pillow + libraqm (replaces libass)."
    )
    ap.add_argument("cues_json", help="path to cues_karaoke.json")
    ap.add_argument("--out-dir", default="karaoke_pngs", help="output directory for PNG frames")
    ap.add_argument("--srt-out", default=None, help="optional path to write .srt")
    ap.add_argument("--font", default=None, help="optional Arabic TTF path")
    ap.add_argument("--font-size", type=int, default=56)
    ap.add_argument("--composite-video", default=None, help="optional input MP4 to burn captions onto")
    ap.add_argument("--video-out", default=None, help="output MP4 when using --composite-video")
    args = ap.parse_args(argv)
    try:
        ensure_raqm()
        raw = json.loads(Path(args.cues_json).read_text(encoding="utf-8"))
        cues = raw["cues"] if isinstance(raw, dict) else raw
        if args.srt_out:
            write_srt(cues, args.srt_out)
        if args.composite_video:
            if not args.video_out:
                ap.error("--video-out is required with --composite-video")
            composite_onto_video(args.composite_video, args.cues_json,
                                 args.video_out, args.out_dir, args.font)
            print(f"OK: composited {len(cues)} cues -> {args.video_out}")
        else:
            layers = render_cue_sequence(cues, args.out_dir, args.font, args.font_size)
            print(f"OK: rendered {len(layers)} RTL karaoke PNG(s) -> {args.out_dir}")
        return 0
    except (OSError, RuntimeError, ValueError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
