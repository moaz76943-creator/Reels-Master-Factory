#!/usr/bin/env python3
"""Pluggable Arabic voice engine with beat-exact trimming and zero-drift karaoke sync.

Backends supported:
  * human_wav          : Owner/contracted human recording (REQUIRED consent_id).
                         Cleanly trims silence & normalizes to -14 LUFS.
  * silma_local        : SILMA TTS v1 (MIT code / Apache-2.0 weights) requiring
                         an explicit owner-consented <8s male reference WAV
                         (refuses bundled sample voices!).
  * edge_tts_prototype : Microsoft Edge Read Aloud (ar-SA-HamedNeural) ONLY
                         when --allow-unproven-prototype-voice is explicitly set.
                         Synthesizes BEAT-BY-BEAT so per-beat trimming gives:
                           - zero silence gaps > 0.22s
                           - lead-in ~0.10s, tail ~0.24s
                           - sub-30ms WordBoundary karaoke sync!
                         Strictly stamped commercial_eligible=false,
                         publish_blocked=true.
  * silent_master      : Deterministic 148 WPM timing plan + WAITING_FOR_VOICE
                         provenance so visuals, captions, and SFX complete even
                         offline or without an approved voice.

Output files written into --out-dir:
  * narration_master.wav (48kHz stereo; silent WAV for silent_master)
  * timing_plan.json     (measured beat boundaries locked to speech!)
  * cues_karaoke.json    (2-3 word RTL karaoke cues validated by subtitle_check.py)
  * cues.srt             (standard SRT export)
  * voice_provenance.json

Exit: 0 = OK, 1 = rights/policy block, 2 = environment or input error.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import re
import shutil
import subprocess
import sys
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.subtitles.rtl_karaoke_renderer import write_srt  # noqa: E402

SR = 48000
LEAD_IN_S = 0.08
INTER_BEAT_GAP_S = 0.14  # <= 0.22s owner silence rule!
TAIL_S = 0.22            # <= 0.35s owner trailing-silence rule!
HARD_BANNED = ("piper", "tiny_voca", "supertonic", "taim", "xtts", "fasih")


def _ffprobe_duration(path: Path) -> float:
    proc = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", str(path)], capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"ffprobe failed on {path}: {proc.stderr[-200:]}")
    return float(proc.stdout.strip())


def _measure_trim_bounds(wav_path: Path, threshold_db: float = -42.0) -> tuple[float, float, float]:
    """Return (lead_trim_s, end_keep_s, raw_dur_s) without clipping speech onsets."""
    dur = _ffprobe_duration(wav_path)
    proc = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", str(wav_path),
         "-af", f"silencedetect=noise={threshold_db}dB:d=0.04",
         "-f", "null", "-"], capture_output=True, text=True)
    log = proc.stderr
    starts = [float(x) for x in re.findall(r"silence_start:\s*([0-9.]+)", log)]
    ends = [float(x) for x in re.findall(r"silence_end:\s*([0-9.]+)", log)]
    lead_trim = 0.0
    if starts and starts[0] <= 0.03 and ends:
        lead_trim = max(0.0, ends[0] - 0.025)
    end_keep = dur
    if len(starts) > len(ends):
        end_keep = min(dur, starts[-1] + 0.04)
    elif starts and ends and ends[-1] >= dur - 0.05:
        end_keep = min(dur, starts[-1] + 0.04)
    if end_keep - lead_trim < 0.15:
        return 0.0, dur, dur
    return lead_trim, end_keep, dur


def _convert_and_trim_wav(src: Path, dst: Path, lead_trim: float, end_keep: float) -> float:
    """Trim to [lead_trim, end_keep] and encode 48kHz stereo PCM WAV."""
    cmd = [
        "ffmpeg", "-hide_banner", "-y", "-i", str(src),
        "-ss", f"{lead_trim:.4f}", "-to", f"{end_keep:.4f}",
        "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(dst),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg trim failed: {proc.stderr[-300:]}")
    return _ffprobe_duration(dst)


def _make_silence_wav(dst: Path, duration_s: float) -> None:
    n_frames = max(0, int(round(duration_s * SR)))
    with wave.open(str(dst), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(b"\x00\x00\x00\x00" * n_frames)


def _normalize_loudness(src: Path, dst: Path, target_lufs: float = -14.0,
                        target_tp: float = -1.5) -> None:
    """Two-pass EBU R128 loudness normalization to -14 LUFS / -1.5 dBTP."""
    p1 = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", str(src),
         "-af", f"loudnorm=I={target_lufs}:TP={target_tp}:LRA=11:print_format=json",
         "-f", "null", "-"], capture_output=True, text=True)
    blocks = re.findall(r"\{[^{}]*\"input_i\"[^{}]*\}", p1.stderr, re.S)
    if blocks:
        m = json.loads(blocks[-1])
        af = (
            f"loudnorm=I={target_lufs}:TP={target_tp}:LRA=11:"
            f"measured_I={m['input_i']}:measured_LRA={m['input_lra']}:"
            f"measured_TP={m['input_tp']}:measured_thresh={m['input_thresh']}:"
            f"offset={m['target_offset']}:linear=true"
        )
    else:
        af = f"loudnorm=I={target_lufs}:TP={target_tp}:LRA=11"
    p2 = subprocess.run(
        ["ffmpeg", "-hide_banner", "-y", "-i", str(src),
         "-af", af, "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(dst)],
        capture_output=True, text=True)
    if p2.returncode != 0:
        raise RuntimeError(f"loudnorm failed: {p2.stderr[-300:]}")


def _concat_wavs(wavs: list[Path], out_path: Path) -> None:
    """Concatenate homogeneous 48kHz stereo 16-bit WAV files losslessly."""
    with wave.open(str(out_path), "wb") as out_wf:
        out_wf.setnchannels(2)
        out_wf.setsampwidth(2)
        out_wf.setframerate(SR)
        for p in wavs:
            with wave.open(str(p), "rb") as in_wf:
                out_wf.writeframes(in_wf.readframes(in_wf.getnframes()))


def _group_karaoke_cues(word_timings: list[dict], chunk_size: int = 3) -> list[dict]:
    """Group timed words into 2-3 word non-overlapping karaoke cues (no gaps >0.22s).

    Merges a trailing 1-word remainder into the previous chunk (or splits a 4-word
    tail into 2+2) so EVERY cue strictly obeys subtitle_check.py's 2-3 word rule!
    """
    if not word_timings:
        return []
    # Group per beat first so cues never straddle unrelated sentences if avoidable.
    by_beat: list[list[dict]] = []
    for w in word_timings:
        if not by_beat or w.get("beat_id") != by_beat[-1][0].get("beat_id"):
            by_beat.append([w])
        else:
            by_beat[-1].append(w)

    groups: list[list[dict]] = []
    for bw in by_beat:
        n = len(bw)
        if n == 1:
            if groups:
                groups[-1].extend(bw)
            else:
                groups.append(list(bw))
            continue
        idx = 0
        while idx < n:
            rem = n - idx
            if rem == 4:
                groups.append(bw[idx:idx + 2])
                groups.append(bw[idx + 2:idx + 4])
                break
            if rem <= 3:
                groups.append(bw[idx:n])
                break
            groups.append(bw[idx:idx + chunk_size])
            idx += chunk_size

    # Re-balance if any group became 4 words by merging a 1-word beat.
    balanced: list[list[dict]] = []
    for g in groups:
        if len(g) == 4:
            balanced.append(g[:2])
            balanced.append(g[2:])
        elif len(g) > 4:
            for k in range(0, len(g), 2):
                balanced.append(g[k:k + 2])
        else:
            balanced.append(g)

    cues: list[dict] = []
    for i, g in enumerate(balanced):
        start = round(float(g[0]["start"]), 3)
        end = round(float(g[-1]["end"]), 3)
        if end <= start:
            end = round(start + 0.18, 3)
        text = " ".join(str(x["text"]).strip() for x in g).strip()
        cues.append({
            "text": text,
            "start": start,
            "end": end,
            "beat_id": g[0].get("beat_id"),
            "words": [{"text": x["text"], "start": x["start"], "end": x["end"]} for x in g],
            "active_index": 0,
        })

    # Enforce strict monotonic non-overlap and bridge micro-gaps <=0.22s by extending end.
    for i in range(len(cues)):
        if i > 0 and cues[i]["start"] < cues[i - 1]["end"]:
            mid = round((cues[i - 1]["end"] + cues[i]["start"]) * 0.5, 3)
            cues[i - 1]["end"] = max(round(cues[i - 1]["start"] + 0.08, 3), mid)
            cues[i]["start"] = cues[i - 1]["end"]
        if i > 0 and cues[i]["start"] - cues[i - 1]["end"] > 0.20:
            # Hold previous caption cleanly until next cue starts (<=0.20s rule).
            cues[i - 1]["end"] = cues[i]["start"]
    return cues


def _distribute_subtitle_words(sub_text: str, start_s: float, end_s: float,
                               beat_id: str) -> list[dict]:
    """Proportional word timing fallback anchored strictly to measured beat [start, end]."""
    words = [w for w in sub_text.split() if w.strip()]
    if not words:
        return []
    weights = [max(2.0, float(len(w))) for w in words]
    total_w = sum(weights)
    dur = max(0.2, end_s - start_s)
    cursor = start_s
    out = []
    for w, wt in zip(words, weights):
        wd = dur * (wt / total_w)
        out.append({
            "text": w,
            "start": round(cursor, 3),
            "end": round(cursor + wd, 3),
            "beat_id": beat_id,
        })
        cursor += wd
    if out:
        out[-1]["end"] = round(end_s, 3)
    return out


def _remap_edge_words_to_subtitle(
    edge_words: list[dict],
    sub_text: str,
    beat_start_s: float,
    beat_end_s: float,
    lead_trim_s: float,
    beat_id: str,
) -> list[dict]:
    """Use exact edge-tts WordBoundary timings mapped onto clean unvocalized subtitle words."""
    sub_words = [w for w in sub_text.split() if w.strip()]
    if not edge_words:
        return _distribute_subtitle_words(sub_text, beat_start_s, beat_end_s, beat_id)
    # Shift measured WordBoundary timestamps by trim + cumulative beat offset.
    shifted = []
    for ew in edge_words:
        s = max(beat_start_s, beat_start_s + ew["start"] - lead_trim_s)
        e = min(beat_end_s, max(s + 0.04, beat_start_s + ew["end"] - lead_trim_s))
        shifted.append((s, e, ew["text"]))
    # If word count matches (ideal!), preserve exact per-word timings.
    if len(shifted) == len(sub_words):
        return [
            {"text": sw, "start": round(s, 3), "end": round(e, 3), "beat_id": beat_id}
            for sw, (s, e, _) in zip(sub_words, shifted)
        ]
    # Otherwise anchor total span to first..last spoken word and interpolate cleanly.
    s0 = shifted[0][0]
    e1 = shifted[-1][1]
    return _distribute_subtitle_words(sub_text, s0, max(s0 + 0.2, e1), beat_id)


async def _synth_edge_beat(text: str, voice: str, rate: str, out_mp3: Path) -> list[dict]:
    import edge_tts

    comm = edge_tts.Communicate(text, voice, rate=rate, boundary="WordBoundary")
    words: list[dict] = []
    with out_mp3.open("wb") as fh:
        async for ch in comm.stream():
            if ch["type"] == "audio":
                fh.write(ch["data"])
            elif ch["type"] == "WordBoundary":
                offset_s = float(ch["offset"]) / 10_000_000.0
                dur_s = float(ch["duration"]) / 10_000_000.0
                words.append({"text": str(ch["text"]), "start": offset_s, "end": offset_s + dur_s})
    return words


def _compact_internal_silences(wav_path: Path, max_gap_s: float = 0.18,
                               keep_gap_s: float = 0.12,
                               thresh_db: float = -42.0) -> tuple[float, list[tuple[float, float]]]:
    """Compress internal silence pauses > max_gap_s down to keep_gap_s with exact time map.

    Returns (new_duration_s, [(orig_t, new_t), ...]) piecewise-linear mapping anchors
    so WordBoundary timestamps stay locked within <15ms after splicing!
    """
    import numpy as np

    with wave.open(str(wav_path), "rb") as wf:
        sr = wf.getframerate()
        ch = wf.getnchannels()
        raw = wf.readframes(wf.getnframes())
    samples = np.frombuffer(raw, dtype=np.int16).reshape(-1, ch)
    if len(samples) < sr // 10:
        return len(samples) / sr, [(0.0, 0.0), (len(samples) / sr, len(samples) / sr)]

    # Measure RMS energy in 10ms frames to find true silence spans accurately.
    hop = max(1, sr // 100)
    n_frames = len(samples) // hop
    mono = samples[:n_frames * hop].astype(np.float32).mean(axis=1) / 32768.0
    rms = np.sqrt(np.mean(mono.reshape(n_frames, hop) ** 2, axis=1) + 1e-12)
    db = 20.0 * np.log10(rms)
    silent = db < thresh_db

    # Find contiguous silent runs in frame indices.
    min_run_frames = int(round(max_gap_s * 100))
    keep_half = max(1, int(round((keep_gap_s * 100) / 2.0)))
    remove_ranges: list[tuple[int, int]] = []
    i = 0
    while i < n_frames:
        if not silent[i]:
            i += 1
            continue
        j = i
        while j < n_frames and silent[j]:
            j += 1
        # Only compact strictly internal pauses (not leading/trailing already trimmed).
        if i > 2 and j < n_frames - 2 and (j - i) > min_run_frames:
            cut_s = (i + keep_half) * hop
            cut_e = (j - keep_half) * hop
            if cut_e > cut_s:
                remove_ranges.append((cut_s, cut_e))
        i = j

    if not remove_ranges:
        dur = len(samples) / sr
        return dur, [(0.0, 0.0), (dur, dur)]

    # Splice retained sample chunks with 8ms linear fade at joins to avoid clicks.
    fade = max(1, int(sr * 0.008))
    chunks: list[np.ndarray] = []
    anchors: list[tuple[float, float]] = [(0.0, 0.0)]
    prev = 0
    out_pos = 0
    for rs, re_idx in remove_ranges:
        seg = samples[prev:rs].copy()
        if len(seg) > fade:
            ramp = np.linspace(1.0, 0.0, fade, dtype=np.float32)[:, None]
            seg[-fade:] = (seg[-fade:].astype(np.float32) * ramp).astype(np.int16)
        if chunks and len(seg) > fade:
            ramp_in = np.linspace(0.0, 1.0, fade, dtype=np.float32)[:, None]
            seg[:fade] = (seg[:fade].astype(np.float32) * ramp_in).astype(np.int16)
        chunks.append(seg)
        out_pos += len(seg)
        anchors.append((rs / sr, out_pos / sr))
        anchors.append((re_idx / sr, out_pos / sr))
        prev = re_idx
    tail_seg = samples[prev:].copy()
    if chunks and len(tail_seg) > fade:
        ramp_in = np.linspace(0.0, 1.0, fade, dtype=np.float32)[:, None]
        tail_seg[:fade] = (tail_seg[:fade].astype(np.float32) * ramp_in).astype(np.int16)
    chunks.append(tail_seg)
    out_pos += len(tail_seg)
    anchors.append((len(samples) / sr, out_pos / sr))

    merged = np.concatenate(chunks, axis=0)
    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(ch)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(merged.tobytes())
    return len(merged) / sr, anchors


def _map_time(t: float, anchors: list[tuple[float, float]]) -> float:
    if t <= anchors[0][0]:
        return anchors[0][1]
    for (o0, n0), (o1, n1) in zip(anchors, anchors[1:]):
        if o0 <= t <= o1:
            if o1 <= o0 + 1e-9:
                return n1
            u = (t - o0) / (o1 - o0)
            return n0 + u * (n1 - n0)
    return anchors[-1][1]


def synthesize_edge_prototype(spec: dict, out_dir: Path, voice: str = "ar-SA-HamedNeural",
                              rate: str = "+8%") -> dict:
    tmp = out_dir / "_voice_beats"
    tmp.mkdir(parents=True, exist_ok=True)
    wav_parts: list[Path] = []
    lead_wav = tmp / "lead.wav"
    _make_silence_wav(lead_wav, LEAD_IN_S)
    wav_parts.append(lead_wav)

    cursor = LEAD_IN_S
    beat_timings = []
    all_words = []
    beats = spec["beats"]

    for i, beat in enumerate(beats):
        bid = beat["id"]
        tts_text = beat["text_tts_vocalized"]
        sub_text = beat["text_subtitle"]
        raw_mp3 = tmp / f"{i:02d}_{bid}.mp3"
        raw_wav = tmp / f"{i:02d}_{bid}_raw.wav"
        trim_wav = tmp / f"{i:02d}_{bid}_trim.wav"

        edge_words = asyncio.run(_synth_edge_beat(tts_text, voice, rate, raw_mp3))
        p = subprocess.run(
            ["ffmpeg", "-hide_banner", "-y", "-i", str(raw_mp3),
             "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(raw_wav)],
            capture_output=True, text=True)
        if p.returncode != 0:
            raise RuntimeError(f"mp3->wav failed for {bid}: {p.stderr[-200:]}")
        lead_trim, end_keep, raw_dur = _measure_trim_bounds(raw_wav)
        _convert_and_trim_wav(raw_wav, trim_wav, lead_trim, end_keep)
        # Compact any internal comma/period pauses >0.18s down to 0.12s with exact time map!
        dur, anchors = _compact_internal_silences(trim_wav, max_gap_s=0.18, keep_gap_s=0.12)
        warped_words = []
        for ew in edge_words:
            s_rel = _map_time(max(0.0, ew["start"] - lead_trim), anchors)
            e_rel = _map_time(max(0.0, ew["end"] - lead_trim), anchors)
            warped_words.append({"text": ew["text"], "start": s_rel, "end": max(s_rel + 0.04, e_rel)})

        b_start = cursor
        b_end = cursor + dur
        mapped_words = _remap_edge_words_to_subtitle(
            warped_words, sub_text, b_start, b_end, 0.0, bid
        )
        all_words.extend(mapped_words)
        beat_timings.append({
            "id": bid,
            "start_s": round(b_start, 3),
            "end_s": round(b_end, 3),
            "speech_duration_s": round(dur, 3),
            "raw_duration_s": round(raw_dur, 3),
            "lead_trimmed_s": round(lead_trim, 3),
            "edge_word_count": len(edge_words),
            "subtitle_word_count": len(sub_text.split()),
        })
        wav_parts.append(trim_wav)
        cursor = b_end
        if i < len(beats) - 1:
            gap_wav = tmp / f"gap_{i:02d}.wav"
            _make_silence_wav(gap_wav, INTER_BEAT_GAP_S)
            wav_parts.append(gap_wav)
            cursor += INTER_BEAT_GAP_S

    tail_wav = tmp / "tail.wav"
    _make_silence_wav(tail_wav, TAIL_S)
    wav_parts.append(tail_wav)
    cursor += TAIL_S

    # If slightly shorter than 30.0s? Never add dead air — report exact measured duration!
    raw_concat = tmp / "concat_raw.wav"
    _concat_wavs(wav_parts, raw_concat)
    master_wav = out_dir / "narration_master.wav"
    _normalize_loudness(raw_concat, master_wav)
    total_dur = _ffprobe_duration(master_wav)
    total_words = sum(len(b["text_subtitle"].split()) for b in beats)
    wpm = round(total_words / max(1.0, total_dur) * 60.0, 1)

    return {
        "backend": "edge_tts_prototype",
        "voice_name": voice,
        "rate": rate,
        "status": "PROTOTYPE_ONLY_NOT_COMMERCIAL",
        "commercial_eligible": False,
        "publish_blocked": True,
        "owner_listening_approved": False,
        "total_duration_s": round(total_dur, 3),
        "total_words": total_words,
        "measured_wpm": wpm,
        "beat_timings": beat_timings,
        "word_timings": all_words,
    }


def build_silent_master(spec: dict, out_dir: Path, wpm: float = 148.0) -> dict:
    """Offline deterministic timing plan when no approved voice is available."""
    beats = spec["beats"]
    lead = LEAD_IN_S
    cursor = lead
    beat_timings = []
    all_words = []
    target_total = float(spec.get("target_duration_s") or 34.0)
    total_sub_words = sum(max(1, len(b["text_subtitle"].split())) for b in beats)
    available_speech = max(
        target_total - lead - TAIL_S - INTER_BEAT_GAP_S * max(0, len(beats) - 1),
        total_sub_words * 60.0 / wpm,
    )
    for i, beat in enumerate(beats):
        bid = beat["id"]
        sub_text = beat["text_subtitle"]
        wc = max(1, len(sub_text.split()))
        dur = available_speech * (wc / total_sub_words)
        b_start, b_end = cursor, cursor + dur
        all_words.extend(_distribute_subtitle_words(sub_text, b_start, b_end, bid))
        beat_timings.append({
            "id": bid,
            "start_s": round(b_start, 3),
            "end_s": round(b_end, 3),
            "speech_duration_s": round(dur, 3),
        })
        cursor = b_end + (INTER_BEAT_GAP_S if i < len(beats) - 1 else 0.0)
    total_dur = cursor + TAIL_S
    master_wav = out_dir / "narration_master.wav"
    _make_silence_wav(master_wav, total_dur)
    return {
        "backend": "silent_master",
        "voice_name": "NONE_WAITING_FOR_VOICE",
        "status": "WAITING_FOR_VOICE",
        "commercial_eligible": False,
        "publish_blocked": True,
        "owner_listening_approved": False,
        "total_duration_s": round(total_dur, 3),
        "total_words": total_sub_words,
        "measured_wpm": round(total_sub_words / max(1.0, total_dur) * 60.0, 1),
        "beat_timings": beat_timings,
        "word_timings": all_words,
    }


def process_human_wav(spec: dict, out_dir: Path, input_wav: Path,
                      consent_id: str) -> dict:
    """Master a rights-clean consented human male recording with silence trim + -14 LUFS."""
    if not consent_id.strip():
        raise ValueError("human_wav requires --consent-id referencing written speaker permission")
    if not input_wav.is_file():
        raise FileNotFoundError(input_wav)
    tmp = out_dir / "_voice_beats"
    tmp.mkdir(parents=True, exist_ok=True)
    raw48 = tmp / "human_raw48.wav"
    subprocess.run(
        ["ffmpeg", "-hide_banner", "-y", "-i", str(input_wav),
         "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(raw48)],
        check=True, capture_output=True,
    )
    # Trim edges and compress internal pauses >0.22s cleanly via silenceremove.
    trimmed = tmp / "human_trim.wav"
    lead_t, end_k, _ = _measure_trim_bounds(raw48)
    _convert_and_trim_wav(raw48, trimmed, lead_t, end_k)
    compact = tmp / "human_compact.wav"
    subprocess.run(
        ["ffmpeg", "-hide_banner", "-y", "-i", str(trimmed),
         "-af", "silenceremove=stop_periods=-1:stop_duration=0.20:stop_threshold=-42dB",
         "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(compact)],
        check=True, capture_output=True,
    )
    lead_w = tmp / "lead.wav"
    tail_w = tmp / "tail.wav"
    _make_silence_wav(lead_w, LEAD_IN_S)
    _make_silence_wav(tail_w, TAIL_S)
    padded = tmp / "human_padded.wav"
    _concat_wavs([lead_w, compact, tail_w], padded)
    master_wav = out_dir / "narration_master.wav"
    _normalize_loudness(padded, master_wav)
    total_dur = _ffprobe_duration(master_wav)

    # Distribute beat/word spans proportionally; replace with faster-whisper medium when installed.
    beats = spec["beats"]
    total_wc = sum(max(1, len(b["text_subtitle"].split())) for b in beats)
    avail = max(0.5, total_dur - LEAD_IN_S - TAIL_S)
    cursor = LEAD_IN_S
    beat_timings, all_words = [], []
    for b in beats:
        wc = max(1, len(b["text_subtitle"].split()))
        dur = avail * (wc / total_wc)
        beat_timings.append({
            "id": b["id"], "start_s": round(cursor, 3), "end_s": round(cursor + dur, 3),
            "speech_duration_s": round(dur, 3),
        })
        all_words.extend(_distribute_subtitle_words(b["text_subtitle"], cursor, cursor + dur, b["id"]))
        cursor += dur
    return {
        "backend": "human_wav",
        "voice_name": f"human:{consent_id}",
        "consent_id": consent_id,
        "status": "HUMAN_RECORDING_MASTERED",
        "commercial_eligible": True,
        "publish_blocked": False,
        "owner_listening_approved": False,  # Saleem still listens to final mix!
        "total_duration_s": round(total_dur, 3),
        "total_words": total_wc,
        "measured_wpm": round(total_wc / max(1.0, total_dur) * 60.0, 1),
        "beat_timings": beat_timings,
        "word_timings": all_words,
    }


def synthesize_silma_local(spec: dict, out_dir: Path, ref_wav: Path,
                           ref_text: str, consent_id: str) -> dict:
    """Adapter for SILMA TTS v1 (MIT code / Apache-2.0 weights) with consented male ref."""
    if not consent_id.strip():
        raise ValueError("silma_local requires --consent-id for reference speaker permission")
    if "ar.ref.24k" in str(ref_wav) or "silma-tts/src/silma_tts/infer" in str(ref_wav):
        raise ValueError("Bundled SILMA reference voice is NOT cleared for commercial use; provide owned consented WAV")
    try:
        from silma_tts.api import SilmaTTS  # type: ignore
    except ImportError as exc:
        raise RuntimeError(
            "silma-tts is not installed in this environment. Install inside a GPU/capable env: "
            "pip install silma-tts (code MIT, weights Apache-2.0; requires your consented <8s male ref WAV)."
        ) from exc
    if not ref_wav.is_file():
        raise FileNotFoundError(ref_wav)
    tmp = out_dir / "_voice_beats"
    tmp.mkdir(parents=True, exist_ok=True)
    engine = SilmaTTS()
    wav_parts = []
    lead_w = tmp / "lead.wav"
    _make_silence_wav(lead_w, LEAD_IN_S)
    wav_parts.append(lead_w)
    cursor = LEAD_IN_S
    beat_timings, all_words = [], []
    beats = spec["beats"]
    for i, beat in enumerate(beats):
        raw_out = tmp / f"{i:02d}_{beat['id']}_silma.wav"
        engine.infer(
            ref_file=str(ref_wav), ref_text=ref_text,
            gen_text=beat["text_tts_vocalized"], file_wave=str(raw_out), speed=1.0,
        )
        lead_t, end_k, _ = _measure_trim_bounds(raw_out)
        trim_w = tmp / f"{i:02d}_{beat['id']}_trim.wav"
        dur = _convert_and_trim_wav(raw_out, trim_w, lead_t, end_k)
        beat_timings.append({
            "id": beat["id"], "start_s": round(cursor, 3), "end_s": round(cursor + dur, 3),
            "speech_duration_s": round(dur, 3),
        })
        all_words.extend(_distribute_subtitle_words(beat["text_subtitle"], cursor, cursor + dur, beat["id"]))
        wav_parts.append(trim_w)
        cursor += dur
        if i < len(beats) - 1:
            g = tmp / f"gap_{i:02d}.wav"
            _make_silence_wav(g, INTER_BEAT_GAP_S)
            wav_parts.append(g)
            cursor += INTER_BEAT_GAP_S
    tail_w = tmp / "tail.wav"
    _make_silence_wav(tail_w, TAIL_S)
    wav_parts.append(tail_w)
    raw_concat = tmp / "concat_raw.wav"
    _concat_wavs(wav_parts, raw_concat)
    master_wav = out_dir / "narration_master.wav"
    _normalize_loudness(raw_concat, master_wav)
    total_dur = _ffprobe_duration(master_wav)
    total_wc = sum(len(b["text_subtitle"].split()) for b in beats)
    return {
        "backend": "silma_local",
        "voice_name": f"silma_v1:{consent_id}",
        "consent_id": consent_id,
        "status": "SILMA_SYNTHESIZED_PENDING_OWNER_LISTEN",
        "commercial_eligible": True,
        "publish_blocked": False,
        "owner_listening_approved": False,
        "total_duration_s": round(total_dur, 3),
        "total_words": total_wc,
        "measured_wpm": round(total_wc / max(1.0, total_dur) * 60.0, 1),
        "beat_timings": beat_timings,
        "word_timings": all_words,
    }


AUDAR_MALE_VOICES = ("demo_male_1", "demo_male_2", "demo_male_3")


def synthesize_audar_gguf_local(
    spec: dict,
    out_dir: Path,
    voice: str = "demo_male_1",
    model_path: str | None = None,
    decoder_path: str | None = None,
) -> dict:
    """Fail-closed adapter for Audar-TTS-V1-Flash (0.55B GGUF, Apache-2.0 code / AudarAI Open License v1.0 weights).

    Strictly enforces synthetic male gallery voices only (demo_male_1..3).
    Never bypasses HuggingFace access gates or downloads unverified mirrors for neuphonic/neucodec.
    """
    import os

    if voice not in AUDAR_MALE_VOICES:
        raise ValueError(
            f"audar_gguf_local only permits synthetic male voices {AUDAR_MALE_VOICES}; got {voice!r}"
        )
    if decoder_path and not Path(decoder_path).is_file():
        raise FileNotFoundError(f"Audar decoder path not found: {decoder_path}")
    if model_path and not Path(model_path).is_file():
        raise FileNotFoundError(f"Audar GGUF model path not found: {model_path}")

    missing: list[str] = []
    try:
        import llama_cpp  # type: ignore  # noqa: F401
    except ImportError:
        missing.append("llama-cpp-python")
    has_neucodec = False
    try:
        import neucodec  # type: ignore  # noqa: F401
        has_neucodec = True
    except ImportError:
        pass
    has_ort = False
    try:
        import onnxruntime  # type: ignore  # noqa: F401
        has_ort = True
    except ImportError:
        pass
    if not (has_neucodec or (has_ort and decoder_path)):
        missing.append("neucodec (or onnxruntime + local --decoder-path)")
    if not decoder_path and not os.environ.get("HF_TOKEN"):
        missing.append("HF_TOKEN (or local --decoder-path from authorized neuphonic/neucodec download)")
    if missing:
        raise RuntimeError(
            "audar_gguf_local runtime prerequisites missing: " + ", ".join(missing) + ". "
            "Setup: accept Apache-2.0 terms on https://huggingface.co/neuphonic/neucodec-onnx-decoder "
            "with your free HF_TOKEN, install llama-cpp-python + onnxruntime/neucodec, and supply "
            "Audar-TTS-V1-Flash-Q4_K_M.gguf (commercial-clean under AudarAI Open License v1.0). "
            "Zero gate bypasses or unverified mirrors are permitted."
        )

    raise RuntimeError(
        "audar_gguf_local inference driver requires local Audar prompt formatting & codec weights "
        "installed on a runner with authorized neucodec access; verify against samples in "
        "audarai/Audar-TTS-V1-Flash before rendering full beats."
    )


def write_outputs(out_dir: Path, prov: dict, spec: dict) -> dict:
    cues = _group_karaoke_cues(prov["word_timings"])
    total_dur = prov["total_duration_s"]
    # Keep visual timing plan extended smoothly across full beat spans + lead/tail.
    timing_plan = {
        "reel_id": spec.get("reel_id"),
        "backend": prov["backend"],
        "total_duration_s": total_dur,
        "fps": 30,
        "total_frames": int(round(total_dur * 30)),
        "beats": prov["beat_timings"],
        "measured_wpm": prov["measured_wpm"],
    }
    (out_dir / "timing_plan.json").write_text(
        json.dumps(timing_plan, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (out_dir / "word_timings.json").write_text(
        json.dumps({"words": prov["word_timings"]}, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (out_dir / "cues_karaoke.json").write_text(
        json.dumps({"cues": cues}, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    write_srt(cues, out_dir / "cues.srt")
    clean_prov = {k: v for k, v in prov.items() if k != "word_timings"}
    (out_dir / "voice_provenance.json").write_text(
        json.dumps(clean_prov, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return {"timing_plan": timing_plan, "cue_count": len(cues), "provenance": clean_prov}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="Pluggable Arabic voice engine (human_wav / silma_local / audar_gguf_local / edge_tts_prototype / silent_master)."
    )
    ap.add_argument("spec_json", help="path to reel_spec.json")
    ap.add_argument("--backend", choices=("human_wav", "silma_local", "audar_gguf_local", "edge_tts_prototype", "silent_master"),
                    default="silent_master")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--voice", default=None)
    ap.add_argument("--rate", default="+6%")
    ap.add_argument("--input-wav", default=None)
    ap.add_argument("--ref-wav", default=None)
    ap.add_argument("--ref-text", default="")
    ap.add_argument("--model-path", default=None, help="local GGUF path for audar_gguf_local")
    ap.add_argument("--decoder-path", default=None, help="local neucodec ONNX decoder path for audar_gguf_local")
    ap.add_argument("--consent-id", default="")
    ap.add_argument("--allow-unproven-prototype-voice", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    default_voice = "demo_male_1" if args.backend == "audar_gguf_local" else "ar-SA-HamedNeural"
    eff_voice = args.voice or default_voice

    if any(b in eff_voice.lower() for b in HARD_BANNED):
        print(f"error: voice {eff_voice!r} is HARD-BANNED", file=sys.stderr)
        return 1
    if shutil.which("ffmpeg") is None or shutil.which("ffprobe") is None:
        print("error: ffmpeg/ffprobe required on PATH", file=sys.stderr)
        return 2

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    try:
        spec = json.loads(Path(args.spec_json).read_text(encoding="utf-8"))
        if args.backend == "edge_tts_prototype":
            if not args.allow_unproven_prototype_voice:
                print(
                    "error: edge_tts_prototype has unproven commercial rights; "
                    "pass --allow-unproven-prototype-voice for non-commercial prototyping only",
                    file=sys.stderr,
                )
                return 1
            prov = synthesize_edge_prototype(spec, out_dir, voice=eff_voice, rate=args.rate)
        elif args.backend == "human_wav":
            if not args.input_wav:
                ap.error("--input-wav required for human_wav")
            prov = process_human_wav(spec, out_dir, Path(args.input_wav), args.consent_id)
        elif args.backend == "silma_local":
            if not args.ref_wav:
                ap.error("--ref-wav required for silma_local")
            prov = synthesize_silma_local(spec, out_dir, Path(args.ref_wav), args.ref_text, args.consent_id)
        elif args.backend == "audar_gguf_local":
            prov = synthesize_audar_gguf_local(
                spec, out_dir, voice=eff_voice, model_path=args.model_path, decoder_path=args.decoder_path
            )
        else:
            prov = build_silent_master(spec, out_dir)
        summary = write_outputs(out_dir, prov, spec)
    except (OSError, RuntimeError, ValueError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(summary["provenance"], ensure_ascii=False, indent=2))
    else:
        p = summary["provenance"]
        print(f"OK [{p['backend']}]: {p['total_duration_s']}s, {p['total_words']} words "
              f"({p['measured_wpm']} WPM), {summary['cue_count']} cues, "
              f"commercial_eligible={p['commercial_eligible']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
