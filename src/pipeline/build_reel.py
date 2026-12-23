#!/usr/bin/env python3
"""End-to-end resumable checkpoint pipeline for Reels-Master-Factory.

Stages (each checkpointed with input SHA-256 in state.json):
  1. validate_script : script_validator + arabic_tts_lint (+ MUSE-03 dictionary)
  2. build_audio     : voice_engine (human_wav / silma_local / edge_tts_prototype /
                       silent_master) + procedural NON-MUSICAL SFX + mix WAVs
  3. render_visual   : headless Chromium -> FFmpeg H.264 yuv420p (1080x1920/30fps)
  4. mux_master      : muxes final MP4 AND separable visual_sfx_master.mp4
                       (so voice can be hot-swapped in seconds without re-rendering!)
  5. qa_and_sheets   : qa_gate + 12-frame contact sheet + 270px shrink sheet

Zero AI quota needed to run locally or swap in a rights-clean human voice!

Exit: 0 = built & prototype QA passed, 1 = QA fail, 2 = environment/input error.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.arabic import arabic_tts_lint, script_validator  # noqa: E402
from src.audio import sfx_synth, voice_engine  # noqa: E402
from src.quality import qa_gate  # noqa: E402
from src.visual.engines import engine_dependency_files, resolve_engine  # noqa: E402
from src.visual.engines.base import compute_content_digest  # noqa: E402

DICT_DEFAULT = ROOT / "contributions/MUSE-03/ARABIC_ERROR_DICTIONARY.json"


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def _fingerprint(settings, paths):
    """Include full inputs, not just names or a prefix. Missing optional files have a distinct key."""
    h = hashlib.sha256(json.dumps(settings, sort_keys=True).encode())
    for raw in paths:
        path = Path(raw)
        h.update(json.dumps(str(path)).encode())
        if not path.is_file():
            h.update(b"missing")
            continue
        digest = hashlib.sha256()
        with path.open("rb") as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(block)
        h.update(digest.digest())
    return h.hexdigest()


def _cache_hit(stage, key, outputs):
    return (stage.get("status") == "DONE" and stage.get("hash") == key
            and all(p.is_file() and p.stat().st_size > 0 for p in outputs)
            and stage.get("outputs") == _fingerprint([], outputs))


def _load_state(state_path: Path) -> dict:
    if state_path.is_file():
        return json.loads(state_path.read_text(encoding="utf-8"))
    return {"stages": {}}


def _save_state(state_path: Path, state: dict) -> None:
    state_path.parent.mkdir(parents=True, exist_ok=True)
    state_path.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")


def _rescale_sfx_events(spec: dict, timing_plan: dict) -> list[dict]:
    """Scale authored sfx_events timestamps onto actual measured beat starts."""
    target_beats = spec.get("beats") or []
    actual_beats = timing_plan.get("beats") or []
    events = spec.get("sfx_events") or []
    if not target_beats or not actual_beats or len(target_beats) != len(actual_beats):
        return events
    total_target = float(spec.get("target_duration_s") or timing_plan["total_duration_s"])
    total_actual = float(timing_plan["total_duration_s"])
    anchors_t = [float(b.get("target_start_s", 0.0)) for b in target_beats] + [total_target]
    anchors_a = [float(b["start_s"]) for b in actual_beats] + [total_actual]
    anchors_a[0] = 0.0

    mapped = []
    for ev in events:
        t = float(ev["t"])
        new_t = t
        for i in range(len(anchors_t) - 1):
            t0, t1 = anchors_t[i], anchors_t[i + 1]
            if t0 <= t <= t1:
                u = (t - t0) / max(1e-6, t1 - t0)
                new_t = anchors_a[i] + u * (anchors_a[i + 1] - anchors_a[i])
                break
        mapped.append({**ev, "t": round(new_t, 3)})
    return mapped


def _mix_voice_and_sfx(narration_wav: Path, sfx_wav: Path, out_wav: Path,
                       target_dur_s: float, silent_backend: bool = False) -> None:
    """Mix narration + subtle non-musical SFX and normalize cleanly to -14 LUFS."""
    if silent_backend:
        # Boost SFX gently for WAITING_FOR_VOICE preview so track passes -14 LUFS check.
        af = "loudnorm=I=-14.0:TP=-1.5:LRA=11"
        cmd = [
            "ffmpeg", "-hide_banner", "-y", "-i", str(sfx_wav),
            "-af", af, "-t", f"{target_dur_s:.3f}",
            "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(out_wav),
        ]
    else:
        # Mix voice (1.0) + subtle SFX (0.85, already authored at -15..-22 dB) then loudnorm -14 LUFS.
        fc = (
            "[0:a]volume=1.0[v];[1:a]volume=0.85[s];"
            "[v][s]amix=inputs=2:duration=first:normalize=0,"
            "loudnorm=I=-14.0:TP=-1.5:LRA=11[aout]"
        )
        cmd = [
            "ffmpeg", "-hide_banner", "-y", "-i", str(narration_wav), "-i", str(sfx_wav),
            "-filter_complex", fc, "-map", "[aout]", "-t", f"{target_dur_s:.3f}",
            "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(out_wav),
        ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"audio mix failed: {proc.stderr[-400:]}")


def _mux_mp4(video_only: Path, audio_wav: Path, out_mp4: Path) -> None:
    cmd = [
        "ffmpeg", "-hide_banner", "-y",
        "-i", str(video_only), "-i", str(audio_wav),
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-shortest", "-movflags", "+faststart", str(out_mp4),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"mux failed: {proc.stderr[-400:]}")


def _write_runtime_rights(base_rights: dict, prov: dict, out_path: Path) -> None:
    """Keep rights manifest strictly honest with whichever voice backend actually ran."""
    manifest = json.loads(json.dumps(base_rights))
    backend = prov["backend"]
    v = manifest.setdefault("voice", {})
    v["engine_id"] = backend
    v["voice_name"] = prov.get("voice_name")
    v["commercial_eligible"] = bool(prov.get("commercial_eligible", False))
    v["publish_blocked"] = bool(prov.get("publish_blocked", True))
    v["owner_listening_approved"] = bool(prov.get("owner_listening_approved", False))
    if backend == "human_wav":
        cid = prov.get("consent_id", "")
        v["provider"] = f"Human recording ({cid})"
        v["layers"] = {
            "code": "N/A (direct human recording)",
            "weights_or_service": "N/A (no AI synthesis)",
            "training_data": "N/A (human voice)",
            "reference_voice": f"VERIFIED written consent {cid}",
            "voice_identity": f"VERIFIED consented speaker {cid}",
            "output": "VERIFIED owned recording",
        }
    elif backend == "audar_gguf_local":
        v["provider"] = "Audar-TTS-V1-Flash (local GGUF, synthetic male gallery voice)"
        v["layers"] = {
            "code": "AudarAI/Audar-TTS-V1 Apache-2.0 + neuphonic/neucodec Apache-2.0",
            "weights_or_service": "AudarAI Open License v1.0 (§2.3/§2.6 unrestricted commercial use, zero royalty) + neucodec Apache-2.0 (gated HF terms)",
            "training_data": "Commercial-licensed release per AudarAI Open License v1.0; verify final output via human listen",
            "reference_voice": f"Synthetic multi-speaker interpolated male voice ({prov.get('voice_name')}) per voices/registry.json",
            "voice_identity": "Non-replicating synthetic male voice (does not resemble any real individual)",
            "output": "No ownership claimed by AudarAI (§4.4); pending owner_listening_approved=true before publish",
        }
    elif backend == "silent_master":
        v["provider"] = "WAITING_FOR_VOICE (non-musical procedural SFX only)"
        v["layers"] = {
            "code": "First-party Python stdlib + numpy",
            "weights_or_service": "NONE (no TTS voice generated yet)",
            "training_data": "NONE",
            "reference_voice": "NONE — WAITING_FOR_VOICE",
            "voice_identity": "NONE — WAITING_FOR_VOICE",
            "output": "Prototype visual+SFX master only; cannot publish without approved narration",
        }
    out_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")


def run_pipeline(
    reel_dir: Path,
    out_dir: Path,
    backend: str = "edge_tts_prototype",
    allow_unproven: bool = False,
    voice_wav: str | None = None,
    consent_id: str = "",
    ref_wav: str | None = None,
    ref_text: str = "",
    voice_name: str | None = None,
    resume: bool = False,
    preset: str = "medium",
    crf: int = 18,
    engine_override: str | None = None,
    variant_override: str | None = None,
    scale_override: float | None = None,
    max_frames: int | None = None,
) -> dict:
    spec_path = reel_dir / "reel_spec.json"
    rights_path = reel_dir / "rights_manifest.json"
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    base_rights = json.loads(rights_path.read_text(encoding="utf-8"))
    reel_id = spec["reel_id"]

    sel = resolve_engine(
        spec,
        engine_override=engine_override,
        variant_override=variant_override,
        scale_override=scale_override,
    )

    out_dir.mkdir(parents=True, exist_ok=True)
    state_path = out_dir / "state.json"
    state = _load_state(state_path) if resume else {"reel_id": reel_id, "stages": {}}
    stages = state["stages"]

    spec_hash = _fingerprint([], [spec_path, DICT_DEFAULT, script_validator.__file__, arabic_tts_lint.__file__])
    t_start = time.time()

    # Stage 1: validate_script
    if not (resume and stages.get("validate_script", {}).get("hash") == spec_hash and (out_dir / "script_validation.json").is_file()):
        print("[1/5] validate_script...", flush=True)
        dict_words = arabic_tts_lint.load_dictionary(DICT_DEFAULT) if DICT_DEFAULT.is_file() else None
        sres = script_validator.validate_spec(spec, dictionary_words=dict_words)
        (out_dir / "script_validation.json").write_text(
            json.dumps(sres, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        if sres["verdict"] != "PASS":
            raise RuntimeError(f"script_validator FAILED: {sres['errors']}")
        stages["validate_script"] = {"status": "DONE", "hash": spec_hash, "wpm": sres["estimated_wpm"]}
        _save_state(state_path, state)
    else:
        print("[1/5] validate_script (cached)", flush=True)

    # Stage 2: build_audio
    if backend == "edge_tts_prototype" and not allow_unproven:
        raise RuntimeError("pass --allow-unproven-prototype-voice for edge_tts_prototype")
    audio_hash = _fingerprint(
        [spec_hash, backend, consent_id, ref_text],
        [rights_path, voice_engine.__file__, sfx_synth.__file__, __file__]
        + [p for p in (voice_wav, ref_wav) if p])
    timing_path = out_dir / "timing_plan.json"
    cues_path = out_dir / "cues_karaoke.json"
    narration_wav = out_dir / "narration_master.wav"
    sfx_wav = out_dir / "sfx_track.wav"
    mix_wav = out_dir / "audio_mix.wav"
    runtime_rights = out_dir / "rights_manifest.runtime.json"

    audio_files = [mix_wav, timing_path, cues_path, narration_wav, sfx_wav, runtime_rights]
    saved_audio = stages.get("build_audio", {})
    if not (resume and saved_audio.get("backend_used") == backend
            and _cache_hit(saved_audio, audio_hash, audio_files)):
        stages.pop("build_audio", None)
        _save_state(state_path, state)
        print(f"[2/5] build_audio (backend={backend})...", flush=True)
        if backend == "edge_tts_prototype":
            try:
                prov = voice_engine.synthesize_edge_prototype(spec, out_dir)
            except Exception as exc:
                print(f"  warning: edge_tts_prototype failed ({exc}); falling back to silent_master", flush=True)
                prov = voice_engine.build_silent_master(spec, out_dir)
                prov["fallback_reason"] = str(exc)
        elif backend == "human_wav":
            prov = voice_engine.process_human_wav(spec, out_dir, Path(voice_wav or ""), consent_id)
        elif backend == "silma_local":
            prov = voice_engine.synthesize_silma_local(spec, out_dir, Path(ref_wav or ""), ref_text, consent_id)
        elif backend == "audar_gguf_local":
            prov = voice_engine.synthesize_audar_gguf_local(
                spec, out_dir, voice=(voice_name or "demo_male_1")
            )
        else:
            prov = voice_engine.build_silent_master(spec, out_dir)

        voice_engine.write_outputs(out_dir, prov, spec)
        timing_plan = json.loads(timing_path.read_text(encoding="utf-8"))
        total_dur = float(timing_plan["total_duration_s"])
        sfx_events = _rescale_sfx_events(spec, timing_plan)
        sfx_info = sfx_synth.render_sfx_track(sfx_events, total_dur, sfx_wav)
        _mix_voice_and_sfx(narration_wav, sfx_wav, mix_wav, total_dur,
                           silent_backend=(prov["backend"] == "silent_master"))
        _write_runtime_rights(base_rights, prov, runtime_rights)
        stages["build_audio"] = {
            "status": "DONE",
            "hash": audio_hash,
            "outputs": _fingerprint([], audio_files),
            "backend_used": prov["backend"],
            "duration_s": total_dur,
            "measured_wpm": prov["measured_wpm"],
            "sfx_events": sfx_info["events_placed"],
        }
        _save_state(state_path, state)
    else:
        print("[2/5] build_audio (cached)", flush=True)

    # Stage 3: render_visual (full-file SHA-256 across engine deps, spec, timing, cues + output integrity check)
    bp_raw = spec.get("blueprint_path")
    bp_path = None
    if bp_raw:
        cand = Path(bp_raw)
        if not cand.is_absolute():
            cand = (reel_dir / cand) if (reel_dir / cand).is_file() else (ROOT / cand)
        if cand.is_file():
            bp_path = cand.resolve()
    dep_files = [*engine_dependency_files(sel), spec_path, timing_path, cues_path]
    if bp_path is not None:
        dep_files.append(bp_path)
    vis_hash = _fingerprint(
        {
            "audio_hash": audio_hash,
            "engine": sel.name,
            "scene_module": sel.scene_module,
            "scene_variant": sel.scene_variant,
            "render_scale": sel.render_scale,
            "preset": preset,
            "crf": crf,
            "max_frames": max_frames,
        },
        dep_files,
    )
    visual_mp4 = out_dir / "visual_only.mp4"
    if not (resume and _cache_hit(stages.get("render_visual", {}), vis_hash, [visual_mp4])):
        stages.pop("render_visual", None)
        _save_state(state_path, state)
        print(
            f"[3/5] render_visual (engine={sel.name}, scene={sel.scene_module}, "
            f"variant={sel.scene_variant}, scale={sel.render_scale})...",
            flush=True,
        )
        rv_kwargs = {
            "scene_module": sel.scene_module,
            "spec_json": spec_path,
            "scene_variant": sel.scene_variant,
            "render_scale": sel.render_scale,
            "preset": preset,
            "crf": crf,
            "max_frames": max_frames,
        }
        if bp_path is not None and sel.name in ("threejs_studio", "editorial_studio"):
            rv_kwargs["blueprint_json"] = bp_path
        rmet = sel.module.render_video(
            timing_path,
            cues_path,
            visual_mp4,
            **rv_kwargs,
        )
        (out_dir / "render_metrics.json").write_text(
            json.dumps(rmet, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        stages["render_visual"] = {**rmet, "status": "DONE", "hash": vis_hash,
                                   "outputs": _fingerprint([], [visual_mp4])}
        _save_state(state_path, state)
    else:
        print("[3/5] render_visual (cached)", flush=True)

    # Stage 4: mux_master (both full prototype AND separable visual+SFX master)
    final_mp4 = out_dir / f"{reel_id}_prototype.mp4"
    sfx_master_mp4 = out_dir / f"{reel_id}_visual_sfx_master.mp4"
    print("[4/5] mux_master...", flush=True)
    _mux_mp4(visual_mp4, mix_wav, final_mp4)
    # Create normalized SFX-only track for instant voice swap without re-rendering video.
    sfx_norm_wav = out_dir / "sfx_only_norm.wav"
    tp = json.loads(timing_path.read_text(encoding="utf-8"))
    _mix_voice_and_sfx(narration_wav, sfx_wav, sfx_norm_wav, float(tp["total_duration_s"]), silent_backend=True)
    _mux_mp4(visual_mp4, sfx_norm_wav, sfx_master_mp4)
    stages["mux_master"] = {
        "status": "DONE",
        "final_mp4": str(final_mp4),
        "visual_sfx_master_mp4": str(sfx_master_mp4),
    }
    _save_state(state_path, state)

    # Stage 5: qa_and_sheets
    print("[5/5] qa_and_sheets...", flush=True)
    contact_jpg = out_dir / f"{reel_id}_contact_sheet.jpg"
    shrink_jpg = out_dir / f"{reel_id}_shrink_270px.jpg"
    used_backend = stages["build_audio"]["backend_used"]
    report = qa_gate.run_qa_gate(
        video_path=str(final_mp4),
        spec_path=str(spec_path),
        rights_path=str(runtime_rights),
        cues_path=str(cues_path),
        kind=spec.get("kind", "cultural"),
        require_loop=True,
        allow_sfx_gaps=(used_backend == "silent_master"),
        contact_sheet=str(contact_jpg),
        shrink_sheet=str(shrink_jpg),
        dictionary_path=str(DICT_DEFAULT) if DICT_DEFAULT.is_file() else None,
    )
    (out_dir / "qa_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    (out_dir / "qa_report.md").write_text(qa_gate.format_markdown(report), encoding="utf-8")
    stages["qa_and_sheets"] = {
        "status": "DONE",
        "technical_gate": report["technical_gate"],
        "rights_gate_prototype": report["rights_gate_prototype"],
        "rights_gate_publish": report["rights_gate_publish"],
        "total_pipeline_wall_s": round(time.time() - t_start, 2),
    }
    _save_state(state_path, state)
    return report


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Build a complete reel with resumable checkpoints & QA.")
    ap.add_argument("reel_dir", help="directory containing reel_spec.json and rights_manifest.json")
    ap.add_argument("--output-dir", required=True, help="output build directory (keep outside git)")
    ap.add_argument("--backend", choices=("edge_tts_prototype", "human_wav", "silma_local", "audar_gguf_local", "silent_master"),
                    default="silent_master")
    ap.add_argument("--voice", default=None, help="voice ID (e.g. demo_male_1..3 for audar_gguf_local)")
    ap.add_argument("--allow-unproven-prototype-voice", action="store_true")
    ap.add_argument("--voice-wav", default=None, help="consented human male WAV for hot-swap")
    ap.add_argument("--consent-id", default="", help="written speaker consent ID")
    ap.add_argument("--ref-wav", default=None, help="owned <8s male ref WAV for silma_local")
    ap.add_argument("--ref-text", default="", help="transcription of --ref-wav")
    ap.add_argument("--resume", action="store_true", help="reuse cached stages from state.json")
    ap.add_argument("--preset", default="medium")
    ap.add_argument("--crf", type=int, default=18)
    ap.add_argument("--engine", choices=("canvas2d", "webgl_3d", "blender_cli"), default=None)
    ap.add_argument("--scene-variant", default=None)
    ap.add_argument("--render-scale", type=float, default=None)
    ap.add_argument("--max-frames", type=int, default=None)
    args = ap.parse_args(argv)
    if shutil.which("ffmpeg") is None or shutil.which("ffprobe") is None:
        print("error: ffmpeg/ffprobe required on PATH", file=sys.stderr)
        return 2
    try:
        report = run_pipeline(
            reel_dir=Path(args.reel_dir),
            out_dir=Path(args.output_dir),
            backend=args.backend,
            allow_unproven=args.allow_unproven_prototype_voice,
            voice_wav=args.voice_wav,
            consent_id=args.consent_id,
            ref_wav=args.ref_wav,
            ref_text=args.ref_text,
            voice_name=args.voice,
            resume=args.resume,
            preset=args.preset,
            crf=args.crf,
            engine_override=args.engine,
            variant_override=args.scene_variant,
            scale_override=args.render_scale,
            max_frames=args.max_frames,
        )
    except (OSError, RuntimeError, ValueError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(qa_gate.format_markdown(report))
    ok = (report["technical_gate"] == "PASS") and (report["rights_gate_prototype"] == "PASS")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
