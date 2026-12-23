#!/usr/bin/env python3
"""Harsh 4-persona mobile viewer simulator & perceptual anti-programmer-art auditor.

Catches the two failure modes that technical QA (6/6 PASS) completely missed on R0001 v3:
  1. Boring textbook Arabic narration unreadable to an ordinary viewer on a phone
     (long lecture clauses, dry numbers in opening, disclaimer jargon, slow pace).
  2. Weak "programmer art" visuals (dark empty void, low-detail primitive blobs,
     muddy low-saturation palettes, repetitive camera worlds).

Zero AI quota, zero network, pure stdlib + NumPy + Pillow + FFmpeg.
Real audience virality ALWAYS remains "UNKNOWN" until real published retention data exists.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

_DIAC = re.compile(r"[\u064b-\u0652\u0670\u0640]")
_CLAUSE_SPLIT = re.compile(r"[،.,؛:!؟…—–\-]+")
_AR_DIGITS = re.compile(r"\d+")

ACADEMIC_PHRASES: list[tuple[str, str]] = [
    ("يتغير زمن", "عبارة أكاديمية مملة بدل وصف بسيط ومباشر"),
    ("حسب حجم", "تفصيل مدرسي يقتل الإيقاع"),
    ("خشونه السطح", "مصطلح تقني ثقيل على المشاهد العادي"),
    ("توصيل الحراره", "صياغة كتاب مدرسي بدل تشبيه يومي"),
    ("غير المطلي", "تنبيه تقني يضعف الإغلاق السريع"),
    ("نحو مئه", "تقريب أكاديمي ثقيل بالبداية"),
    ("نحو عشر", "رقم كسري جاف للمشاهد العادي"),
    ("مما يؤدي", "ربط أكاديمي رتيب"),
    ("الجدير بالذكر", "أسلوب مقالات رسمية ممل"),
    ("فيما يلي", "أسلوب محاضرات"),
    ("بناء علي", "أسلوب تقارير رسمية"),
    ("وفقا ل", "أسلوب أوراق علمية"),
    ("بصوره عامه", "حشو مدرسي"),
    ("جدير بالاشاره", "حشو رسمي"),
]

DRY_OPENING_TOKENS = (
    "درجه",
    "درجه مئويه",
    "مئه",
    "مائه",
    "مئتي",
    "مائتي",
    "نحو",
    "تقريبا",
    "بالمئه",
    "ضعفا",
    "مليمتر",
    "ملليمتر",
    "ميكرومتر",
    "معامل",
    "توصيل",
)

HOOK_TENSION_TOKENS = (
    "ليش",
    "لماذا",
    "كيف",
    "لو ",
    "لكن",
    "تخيل",
    "توقعت",
    "السر",
    "سر ",
    "الغريب",
    "مستحيل",
    "فجاه",
    "يرفض",
    "ترفض",
    "يطير",
    "تطير",
    "ينفجر",
    "تنفجر",
    "يختفي",
    "تختفي",
    "يلزق",
    "ما تنكسر",
    "ما تتسخ",
    "بلا ",
    "بدون ",
    "!",
    "؟",
)


def _norm_ar(text: str) -> str:
    s = _DIAC.sub("", str(text))
    s = (
        s.replace("أ", "ا")
        .replace("إ", "ا")
        .replace("آ", "ا")
        .replace("ة", "ه")
        .replace("ى", "ي")
        .replace("ؤ", "و")
        .replace("ئ", "ي")
    )
    return re.sub(r"\s+", " ", s).strip().lower()


def _words(text: str) -> list[str]:
    return [w for w in re.split(r"\s+", str(text).strip()) if w]


def audit_script_engagement(spec: dict[str, Any]) -> dict[str, Any]:
    """Audit Arabic reel_spec.json for ordinary-viewer clarity, curiosity, and anti-boredom."""
    beats = spec.get("beats") or []
    target_dur = float(spec.get("target_duration_s") or 35.0)
    flags: list[dict[str, Any]] = []
    fixes: list[str] = []

    penalty = 0.0
    if not beats:
        return {
            "script_score": 0.0,
            "boredom_risk": "CRITICAL",
            "metrics": {"beat_count": 0},
            "flags": [{"code": "EMPTY_SCRIPT", "beat": 0, "detail": "لا توجد مشاهد في النص"}],
            "suggested_fixes": ["اكتب سيناريو من 5-7 لقطات سريعة بجمل قصيرة مفهومة فوراً."],
        }

    academic_hits: list[str] = []
    long_clauses: list[tuple[int, int, str]] = []
    verbose_beats: list[tuple[int, int]] = []
    verbose_display: list[tuple[int, int, str]] = []

    for bi, beat in enumerate(beats):
        sub = str(beat.get("text_subtitle") or beat.get("text_tts_vocalized") or "")
        disp = str(beat.get("text_display") or "")
        norm_sub = _norm_ar(sub)

        for phrase, reason in ACADEMIC_PHRASES:
            if phrase in norm_sub:
                academic_hits.append(f"B{bi}: '{phrase}' ({reason})")
                flags.append({"code": "ACADEMIC_TEXTBOOK_PHRASE", "beat": bi, "time_s": float(beat.get("target_start_s", bi * 5)), "detail": f"عبارة جافة '{phrase}': {reason}"})

        # Check clauses for lecture cadence (> 11 words without pause).
        for cl in _CLAUSE_SPLIT.split(sub):
            cw = _words(cl)
            if len(cw) > 11:
                long_clauses.append((bi, len(cw), " ".join(cw[:8]) + "..."))
                flags.append({"code": "LONG_LECTURE_CLAUSE", "beat": bi, "time_s": float(beat.get("target_start_s", bi * 5)), "detail": f"جملة طويلة ({len(cw)} كلمة بلا توقف) تُشعر المشاهد بالمحاضرة"})

        bw = _words(sub)
        if len(bw) > 22:
            verbose_beats.append((bi, len(bw)))
            flags.append({"code": "VERBOSE_BEAT", "beat": bi, "time_s": float(beat.get("target_start_s", bi * 5)), "detail": f"المشهد {bi+1} فيه {len(bw)} كلمة (الحد الجذاب ≤ 22)"})

        # On-screen display headline check (ignore pipe-separated sub-titles, check each part & total).
        disp_words = _words(disp.replace("|", " "))
        if len(disp_words) > 7:
            verbose_display.append((bi, len(disp_words), disp[:50]))
            flags.append({"code": "VERBOSE_ON_SCREEN_TEXT", "beat": bi, "time_s": float(beat.get("target_start_s", bi * 5)), "detail": f"نص الشاشة طويل ({len(disp_words)} كلمات — خلّيه ≤ 7 كلمات خطّافة)"})

    penalty += min(36.0, len(academic_hits) * 9.0)
    penalty += min(20.0, len(long_clauses) * 6.0)
    penalty += min(16.0, len(verbose_beats) * 6.0)
    penalty += min(14.0, len(verbose_display) * 4.5)

    # Opening Beat 0 audit.
    b0_text = str(beats[0].get("text_subtitle") or spec.get("hook_text") or "")
    b0_norm = _norm_ar(b0_text)
    b0_first10 = " ".join(_words(b0_norm)[:10])
    dry_hits = [tok for tok in DRY_OPENING_TOKENS if tok in b0_first10]
    if _AR_DIGITS.search(b0_first10):
        dry_hits.append("digits")
    has_dry_opening = bool(dry_hits)
    if has_dry_opening:
        penalty += 18.0
        flags.append({"code": "DRY_NUMBERS_IN_OPENING", "beat": 0, "time_s": 0.0, "detail": f"أرقام/قياسات جافة بأول 10 كلمات ({', '.join(dry_hits[:4])}) قبل بناء الفضول"})
        fixes.append("احذف الأرقام والقياسات من أول جملة: ابدأ بمشهد يومي غريب أو سؤال يصدم المشاهد.")

    has_hook_tension = any(tok in b0_norm for tok in HOOK_TENSION_TOKENS) or any(tok in _norm_ar(spec.get("hook_text", "")) for tok in HOOK_TENSION_TOKENS)
    if not has_hook_tension:
        penalty += 16.0
        flags.append({"code": "WEAK_CURIOSITY_HOOK", "beat": 0, "time_s": 0.0, "detail": "الافتتاحية تفتقر لصراع أو سؤال أو مفارقة تشد الفضول"})
        fixes.append("افتح بسؤال يومي قصير أو مفارقة واضحة: ليش/كيف/تخيّل/بدون...")

    # Average beat span / pacing.
    avg_beat_s = target_dur / max(1, len(beats))
    if avg_beat_s > 5.5:
        penalty += min(15.0, (avg_beat_s - 5.5) * 5.0)
        flags.append({"code": "SLOW_STORY_PACE", "beat": -1, "time_s": 0.0, "detail": f"متوسط طول الفقرة {avg_beat_s:.1f}s (بطيء جداً — قسّمها إلى لقطات أسرع ≤ 5.5s)"})
        fixes.append("قسّم الشرح إلى 6-8 لقطات سريعة بدل 4-5 فقرات طويلة.")

    if academic_hits:
        fixes.append("حوّل الجمل العلمية/التنبيهات الأكاديمية إلى لغة عربية بسيطة ومباشرة يفهمها أي شاب على الهاتف.")
    if long_clauses:
        fixes.append("اقطع كل جملة إلى 5-9 كلمات سريعة بين كل فاصلة أو نقطة.")
    if verbose_display:
        fixes.append("اختصر عنوان الشاشة إلى 3-5 كلمات ضخمة وواضحة فقط.")

    # Small bonus for brisk storytelling (6+ beats) and clean punchy opening.
    bonus = 0.0
    if len(beats) >= 6 and not has_dry_opening and has_hook_tension:
        bonus += 4.0

    score = max(0.0, min(100.0, 100.0 - penalty + bonus))
    if score >= 78.0:
        risk = "LOW"
    elif score >= 60.0:
        risk = "MEDIUM"
    elif score >= 45.0:
        risk = "HIGH"
    else:
        risk = "CRITICAL"

    return {
        "script_score": round(score, 1),
        "boredom_risk": risk,
        "metrics": {
            "beat_count": len(beats),
            "avg_beat_duration_s": round(avg_beat_s, 2),
            "academic_phrase_hits": len(academic_hits),
            "long_lecture_clauses": len(long_clauses),
            "verbose_beats": len(verbose_beats),
            "verbose_display_beats": len(verbose_display),
            "dry_numbers_in_opening": has_dry_opening,
            "has_hook_tension": has_hook_tension,
        },
        "flags": flags,
        "suggested_fixes": fixes or ["النص واضح وسريع ومفهوم للمشاهد العادي."],
    }


def _extract_video_frames_rgb(video_path: str | Path, fps: float = 1.0, width: int = 180, height: int = 320) -> np.ndarray:
    cmd = [
        "ffmpeg", "-v", "error", "-i", str(video_path),
        "-vf", f"fps={fps},scale={width}:{height}",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-",
    ]
    raw = subprocess.check_output(cmd)
    frame_bytes = width * height * 3
    n = len(raw) // frame_bytes
    if n == 0:
        raise RuntimeError(f"no frames decoded from {video_path}")
    return np.frombuffer(raw[: n * frame_bytes], dtype=np.uint8).reshape(n, height, width, 3).astype(np.float32) / 255.0


def _load_stills_rgb(image_paths: list[str | Path], width: int = 180, height: int = 320) -> np.ndarray:
    arrs: list[np.ndarray] = []
    for p in image_paths:
        with Image.open(p) as img:
            rgb = img.convert("RGB").resize((width, height), Image.Resampling.BILINEAR)
            arrs.append(np.asarray(rgb, dtype=np.float32) / 255.0)
    if not arrs:
        raise ValueError("no image paths provided")
    return np.stack(arrs, axis=0)


def audit_visual_frames(frames: np.ndarray, sample_fps: float = 1.0, source_kind: str = "video") -> dict[str, Any]:
    """Perceptual anti-programmer-art audit on float32 RGB frames (N, H, W, 3) in [0, 1]."""
    if frames.ndim != 4 or frames.shape[-1] != 3:
        raise ValueError(f"expected (N, H, W, 3) frames, got {frames.shape}")
    n, h, w, _ = frames.shape
    luma = 0.2126 * frames[:, :, :, 0] + 0.7152 * frames[:, :, :, 1] + 0.0722 * frames[:, :, :, 2]
    gx = np.abs(np.diff(luma, axis=2, prepend=luma[:, :, :1]))
    gy = np.abs(np.diff(luma, axis=1, prepend=luma[:, :1, :]))
    grad = gx + gy

    # Exclude bottom caption band (y 68%..88%) from detail density so subtitles don't fake geometric richness.
    band_mask = np.ones(h, dtype=bool)
    band_mask[int(h * 0.68):int(h * 0.88)] = False
    grad_no_cap = grad[:, band_mask, :]

    dead_void_ratio = float(np.mean((luma < 0.22) & (grad < 0.025)))
    detail_density = float(np.mean(grad_no_cap > 0.06))

    mx = frames.max(axis=3)
    mn = frames.min(axis=3)
    sat = np.where(mx > 1e-4, (mx - mn) / np.maximum(mx, 1e-4), 0.0)
    mean_sat = float(np.mean(sat))

    p95 = np.percentile(luma, 95, axis=(1, 2))
    p05 = np.percentile(luma, 5, axis=(1, 2))
    dynamic_range = float(np.mean(p95 - p05))

    # Sample up to 12 evenly spaced shots (~3s apart for video, or all stills).
    if source_kind == "video" and n > 12:
        step = max(1, int(round(3.0 * sample_fps)))
        sub = frames[::step]
        sub_grad = grad[::step]
    else:
        sub = frames
        sub_grad = grad

    hist_vecs: list[np.ndarray] = []
    layout_vecs: list[np.ndarray] = []
    for f, gf in zip(sub, sub_grad):
        hr, _ = np.histogram(f[:, :, 0], bins=16, range=(0.0, 1.0))
        hg, _ = np.histogram(f[:, :, 1], bins=16, range=(0.0, 1.0))
        hb, _ = np.histogram(f[:, :, 2], bins=16, range=(0.0, 1.0))
        hv = np.concatenate([hr, hg, hb]).astype(np.float64)
        hv /= (np.linalg.norm(hv) + 1e-9)
        hist_vecs.append(hv)

        # 4x4 spatial edge-energy descriptor.
        grid = np.zeros(16, dtype=np.float64)
        gh, gw = max(1, h // 4), max(1, w // 4)
        for ry in range(4):
            for cx in range(4):
                cell = gf[ry * gh:(ry + 1) * gh, cx * gw:(cx + 1) * gw]
                grid[ry * 4 + cx] = float(np.mean(cell))
        grid /= (np.linalg.norm(grid) + 1e-9)
        layout_vecs.append(grid)

    if len(hist_vecs) >= 2:
        sims = [float(np.dot(hist_vecs[i], hist_vecs[j])) for i in range(len(hist_vecs)) for j in range(i + 1, len(hist_vecs))]
        dists = [float(np.linalg.norm(layout_vecs[i] - layout_vecs[j])) for i in range(len(layout_vecs)) for j in range(i + 1, len(layout_vecs))]
        median_sim = float(np.median(sims))
        high_sim_ratio = float(np.mean(np.array(sims) > 0.85))
        spatial_variety = float(np.mean(dists))
    else:
        median_sim = 0.0
        high_sim_ratio = 0.0
        spatial_variety = 0.0

    # Per-frame void series for attention curve.
    frame_void = np.mean((luma < 0.22) & (grad < 0.025), axis=(1, 2)).tolist()

    flags: list[dict[str, Any]] = []
    fixes: list[str] = []
    penalty = 0.0

    if dead_void_ratio > 0.35:
        penalty += 28.0 + min(14.0, (dead_void_ratio - 0.35) * 60.0)
        flags.append({"code": "EMPTY_VOID_SYNDROME", "time_s": 0.0, "detail": f"نسبة الفراغ المظلم {dead_void_ratio*100:.1f}% — يبدو كمجسم معزول بفراغ أسود!"})
        fixes.append("ابنِ بيئة استوديو مضيئة ومتكاملة (طاولة، جدار خلفي، ملمس حقيقي) بدل الفراغ الأسود.")
    elif dead_void_ratio > 0.25:
        penalty += 14.0 + (dead_void_ratio - 0.25) * 80.0
        flags.append({"code": "DARK_EMPTY_BACKGROUND", "time_s": 0.0, "detail": f"خلفية مظلمة فارغة {dead_void_ratio*100:.1f}% (الهدف ≤ 25%)"})
        fixes.append("ارفع إضاءة الاستوديو وأضف عمقاً وتفاصيل مادية بالخلفية.")

    if detail_density < 0.10:
        penalty += 22.0 + min(12.0, (0.10 - detail_density) * 200.0)
        flags.append({"code": "LOW_GEOMETRY_BLOB_ART", "time_s": 0.0, "detail": f"كثافة التفاصيل الهندسية منخفضة جداً ({detail_density*100:.1f}% — يبدو ككرة بدائية)"})
        fixes.append("استخدم مجسمات حقيقية بملمس PBR وتفاصيل ميكانيكية/معمارية (Three.js أو Editorial Layered Vector).")

    if mean_sat < 0.32:
        penalty += min(16.0, (0.32 - mean_sat) * 90.0)
        flags.append({"code": "MUDDY_LOW_VIBRANCY_PALETTE", "time_s": 0.0, "detail": f"تشبّع الألوان باهت ({mean_sat:.3f} < 0.32)"})
        fixes.append("ارفع حيوية الألوان بتباين واضح بين الخلفية والبطل البصري.")

    if dynamic_range < 0.50:
        penalty += min(12.0, (0.50 - dynamic_range) * 50.0)
        flags.append({"code": "FLAT_LOW_CONTRAST", "time_s": 0.0, "detail": f"تباين إضاءة مسطّح ({dynamic_range:.2f} < 0.50)"})
        fixes.append("أضف إضاءة رئيسية قوية مع ظلال حقيقية واضحة وإبراز الحواف.")

    if len(hist_vecs) >= 2 and (high_sim_ratio > 0.45 or median_sim > 0.82):
        penalty += 18.0 + min(10.0, max(0.0, high_sim_ratio - 0.45) * 35.0)
        flags.append({"code": "REPETITIVE_VISUAL_WORLD", "time_s": 0.0, "detail": f"تشابه اللقطات مرتفع جداً ({high_sim_ratio*100:.1f}% أزواج متشابهة، وسيط {median_sim:.2f})"})
        fixes.append("غيّر زاوية الكاميرا ولون الخلفية وتكوين المشهد بوضوح مع كل انتقالة.")

    if len(layout_vecs) >= 2 and spatial_variety < 0.25:
        penalty += 12.0
        flags.append({"code": "STATIC_CENTER_COMPOSITION", "time_s": 0.0, "detail": f"تنوّع التوزيع البصري ضعيف ({spatial_variety:.2f} < 0.25)"})
        fixes.append("بدّل بين لقطة واسعة، لقطة مقربة، مقطع عرضي، وتقسيم مقارنة بدل إبقاء البطل بالمنتصف.")

    visual_score = max(0.0, min(100.0, 100.0 - penalty))
    return {
        "visual_score": round(visual_score, 1),
        "samples": n,
        "metrics": {
            "dead_void_ratio": round(dead_void_ratio, 4),
            "detail_density": round(detail_density, 4),
            "mean_saturation": round(mean_sat, 3),
            "dynamic_range": round(dynamic_range, 3),
            "median_cross_shot_sim": round(median_sim, 3),
            "high_sim_pairs_ratio": round(high_sim_ratio, 3),
            "spatial_layout_variety": round(spatial_variety, 3),
        },
        "frame_void_series": [round(float(x), 3) for x in frame_void],
        "flags": flags,
        "suggested_fixes": fixes or ["البيئة البصرية غنية وحيوية ومتنوعة."],
    }


def audit_visual_craft(video_path: str | Path, sample_fps: float = 1.0) -> dict[str, Any]:
    frames = _extract_video_frames_rgb(video_path, fps=sample_fps)
    res = audit_visual_frames(frames, sample_fps=sample_fps, source_kind="video")
    res["source"] = str(video_path)
    return res


def audit_stills_craft(image_paths: list[str | Path]) -> dict[str, Any]:
    frames = _load_stills_rgb(image_paths)
    res = audit_visual_frames(frames, sample_fps=0.2, source_kind="stills")
    res["source"] = [str(p) for p in image_paths]
    return res


def simulate_mobile_retention(
    spec: dict[str, Any] | None = None,
    video_path: str | Path | None = None,
    stills: list[str | Path] | None = None,
) -> dict[str, Any]:
    """Run 4 ruthless viewer personas blending script clarity and visual perceptual craft."""
    if spec is None and video_path is None and not stills:
        raise ValueError("provide at least one of spec, video_path, or stills")

    script_res = audit_script_engagement(spec) if spec is not None else None
    if video_path is not None:
        vis_res = audit_visual_craft(video_path, sample_fps=1.0)
    elif stills:
        vis_res = audit_stills_craft(stills)
    else:
        vis_res = None

    s_score = script_res["script_score"] if script_res is not None else None
    v_score = vis_res["visual_score"] if vis_res is not None else None
    sm = script_res["metrics"] if script_res is not None else {}
    vm = vis_res["metrics"] if vis_res is not None else {}

    def _safe(val: float | None, fallback: float = 70.0) -> float:
        return float(val) if val is not None else fallback

    # 4 ruthless personas (0..100).
    impatient = 0.0
    if s_score is not None and v_score is not None:
        open_pen = (22.0 if sm.get("dry_numbers_in_opening") else 0.0) + (20.0 if not sm.get("has_hook_tension") else 0.0)
        void_pen = max(0.0, (vm.get("dead_void_ratio", 0.0) - 0.22) * 80.0)
        blob_pen = max(0.0, (0.11 - vm.get("detail_density", 0.12)) * 220.0)
        impatient = max(0.0, min(100.0, 0.45 * s_score + 0.55 * v_score - 0.5 * open_pen - 0.4 * void_pen - 0.3 * blob_pen))
    elif s_score is not None:
        open_pen = (22.0 if sm.get("dry_numbers_in_opening") else 0.0) + (20.0 if not sm.get("has_hook_tension") else 0.0)
        impatient = max(0.0, min(100.0, s_score - 0.4 * open_pen))
    else:
        impatient = _safe(v_score)

    ordinary_ar = (
        max(0.0, min(100.0, s_score - min(15.0, sm.get("academic_phrase_hits", 0) * 3.0)))
        if s_score is not None
        else _safe(v_score)
    )

    if v_score is not None:
        disp_pen = (sm.get("verbose_display_beats", 0) * 6.0) if script_res else 0.0
        rep_pen = max(0.0, (vm.get("high_sim_pairs_ratio", 0.0) - 0.35) * 40.0)
        mute_viewer = max(0.0, min(100.0, v_score - disp_pen - rep_pen))
        art_dir = max(0.0, min(100.0, v_score - max(0.0, (vm.get("dead_void_ratio", 0.0) - 0.25) * 50.0)))
    else:
        mute_viewer = _safe(s_score)
        art_dir = _safe(s_score)

    persona_scores = {
        "impatient_scroller": round(impatient, 1),
        "ordinary_arabic_viewer": round(ordinary_ar, 1),
        "mute_viewer": round(mute_viewer, 1),
        "harsh_art_director": round(art_dir, 1),
    }

    # Min-anchored blend: a terrible script OR terrible visual CANNOT hide behind the other!
    if s_score is not None and v_score is not None:
        mean_4 = float(np.mean(list(persona_scores.values())))
        min_head = min(s_score, v_score)
        combined = 0.55 * mean_4 + 0.45 * min_head
    else:
        combined = float(np.mean(list(persona_scores.values())))

    combined = round(max(0.0, min(100.0, combined)), 1)
    if combined < 60.0:
        verdict = "REJECT_BORING_OR_UGLY"
    elif combined < 78.0:
        verdict = "NEEDS_MAJOR_UPGRADE"
    else:
        verdict = "PROMISING_PROTOTYPE"

    # Build simple attention curve (every 2s) + swipe-risk events.
    dur = float(spec.get("target_duration_s", 35.0)) if spec else float((vis_res or {}).get("samples", 30))
    attention_curve: list[dict[str, Any]] = []
    swipe_risks: list[dict[str, Any]] = []
    att = 100.0
    for t in range(0, int(math.ceil(dur)) + 1, 2):
        drop = 2.0
        reason = None
        if t == 2 and script_res and (sm.get("dry_numbers_in_opening") or not sm.get("has_hook_tension")):
            drop += 24.0
            reason = "المشاهد العادي سحّب الشاشة بأول ثانيتين بسبب بداية جافة/بلا فضول"
            swipe_risks.append({"t_s": t, "persona": "impatient_scroller", "reason": reason})
        if t == 4 and vis_res and vm.get("dead_void_ratio", 0.0) > 0.35:
            drop += 18.0
            reason = "فراغ مظلم وشكل بدائي — المشاهد ظنه رندراً رخيصاً"
            swipe_risks.append({"t_s": t, "persona": "harsh_art_director", "reason": reason})
        if t >= 10 and vis_res and vm.get("high_sim_pairs_ratio", 0.0) > 0.45 and t % 8 == 2:
            drop += 10.0
            swipe_risks.append({"t_s": t, "persona": "mute_viewer", "reason": "نفس الشكل واللون يتكرر بلا تجدد بصري"})
        if script_res:
            for fl in script_res["flags"]:
                if fl["code"] in ("ACADEMIC_TEXTBOOK_PHRASE", "LONG_LECTURE_CLAUSE") and abs(fl.get("time_s", -99) - t) <= 1.2:
                    drop += 7.0
                    swipe_risks.append({"t_s": t, "persona": "ordinary_arabic_viewer", "reason": fl["detail"]})
                    break
        att = max(5.0, att - drop)
        attention_curve.append({"t_s": t, "simulated_attention_pct": round(att, 1)})

    all_fixes: list[str] = []
    if script_res:
        all_fixes.extend(script_res["suggested_fixes"])
    if vis_res:
        all_fixes.extend(vis_res["suggested_fixes"])
    # Deduplicate preserving order.
    dedup_fixes = list(dict.fromkeys(all_fixes))

    return {
        "viewer_sim_score": combined,
        "verdict": verdict,
        "real_audience": "UNKNOWN",
        "warning": "محاكاة قاسية لاكتشاف الملل والضعف البصري مبكراً — لا تثبت الفيروسية قبل نشر حقيقي.",
        "persona_scores": persona_scores,
        "script_audit": script_res,
        "visual_audit": vis_res,
        "swipe_risk_events": swipe_risks[:12],
        "attention_curve": attention_curve,
        "top_fixes": dedup_fixes,
    }


def format_markdown(report: dict[str, Any]) -> str:
    lines = [
        f"# Harsh Mobile Viewer Review — `{report['verdict']}` (`{report['viewer_sim_score']}/100`)",
        "",
        f"- **Real Audience:** `{report['real_audience']}` ({report['warning']})",
        f"- **Personas:** {report['persona_scores']}",
    ]
    if report.get("script_audit"):
        sa = report["script_audit"]
        lines.append(f"- **Script Score:** `{sa['script_score']}/100` (Boredom risk: `{sa['boredom_risk']}`)")
    if report.get("visual_audit"):
        va = report["visual_audit"]
        lines.append(f"- **Visual Score:** `{va['visual_score']}/100` | Metrics: `{va['metrics']}`")
    lines.append("")
    lines.append("## Flaws First")
    flags = []
    if report.get("script_audit"):
        flags.extend(report["script_audit"]["flags"])
    if report.get("visual_audit"):
        flags.extend(report["visual_audit"]["flags"])
    if not flags:
        lines.append("- None triggered (still requires real human review!).")
    else:
        for fl in flags[:15]:
            lines.append(f"- `[{fl['code']}]` (t≈{fl.get('time_s', 0):.0f}s): {fl['detail']}")
    lines.append("")
    lines.append("## Priority Fixes")
    for fx in report.get("top_fixes") or []:
        lines.append(f"- {fx}")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Harsh 4-persona mobile viewer simulator & anti-programmer-art critic.")
    ap.add_argument("--spec", default=None, help="path to reel_spec.json")
    ap.add_argument("--video", default=None, help="path to MP4 video")
    ap.add_argument("--stills-dir", default=None, help="directory containing PNG/JPG preview stills")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--md-out", default=None)
    args = ap.parse_args(argv)
    try:
        spec = json.loads(Path(args.spec).read_text(encoding="utf-8")) if args.spec else None
        stills = None
        if args.stills_dir:
            sd = Path(args.stills_dir)
            stills = sorted(p for p in sd.iterdir() if p.is_file() and p.suffix.lower() in (".png", ".jpg", ".jpeg"))
        report = simulate_mobile_retention(spec=spec, video_path=args.video, stills=stills)
    except (OSError, RuntimeError, ValueError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    md = format_markdown(report)
    if args.md_out:
        Path(args.md_out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.md_out).write_text(md, encoding="utf-8")
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(md)
    return 0 if report["verdict"] == "PROMISING_PROTOTYPE" else 1


if __name__ == "__main__":
    sys.exit(main())
