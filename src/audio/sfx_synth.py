#!/usr/bin/env python3
"""Procedural NON-MUSICAL SFX synthesizer & timeline mixer (48kHz stereo WAV).

100% original code-generated physical sound cues — ZERO music, ZERO melody,
ZERO pitched chords, ZERO external samples (fully commercial-clean).

Available non-musical tactile cues:
  * air_whoosh : band-pass filtered noise sweep for smooth camera dollies
  * soft_pop   : brief damped air-burst transient (~45ms) for callout reveals
  * tick_click : crisp 18ms mechanical click for thermometer / timer steps
  * steam_hiss : gentle high-frequency vapor hiss (~0.65s) for evaporation
  * lock_snap  : subtle mechanical double-click for rule/loop payoffs

Exit: 0 = WAV written, 2 = invalid input. Requires numpy + stdlib wave.
"""
from __future__ import annotations

import argparse
import json
import sys
import wave
from pathlib import Path

import numpy as np

SR = 48000


def _moving_avg(x: np.ndarray, win: int) -> np.ndarray:
    win = max(1, int(win))
    if win == 1:
        return x
    kernel = np.ones(win, dtype=np.float32) / float(win)
    return np.convolve(x, kernel, mode="same")


def _highpass_diff(x: np.ndarray, alpha: float = 0.92) -> np.ndarray:
    y = np.empty_like(x)
    y[0] = x[0]
    for i in range(1, len(x)):
        y[i] = alpha * (y[i - 1] + x[i] - x[i - 1])
    return y


def _make_cue(kind: str, seed: int = 42) -> np.ndarray:
    rng = np.random.default_rng(seed)
    if kind == "air_whoosh":
        dur = 0.38
        n = int(SR * dur)
        t = np.linspace(0.0, 1.0, n, dtype=np.float32)
        noise = rng.standard_normal(n).astype(np.float32)
        # Smooth bandpass approximation: subtract wider avg from narrower avg.
        band = _moving_avg(noise, 10) - _moving_avg(noise, 68)
        env = np.maximum(0.0, np.sin(np.pi * t)) ** 1.8
        # Gentle stereo pan from left to right.
        sig = band * env
        peak = float(np.max(np.abs(sig)) + 1e-6)
        sig = sig / peak * 0.65
        pan_l = np.cos(t * np.pi * 0.35 + 0.25)
        pan_r = np.sin(t * np.pi * 0.35 + 0.25)
        return np.stack([sig * pan_l, sig * pan_r], axis=1)

    if kind == "soft_pop":
        dur = 0.055
        n = int(SR * dur)
        t = np.linspace(0.0, dur, n, dtype=np.float32)
        # Pure unpitched damped air transient (fast impulse + noise puff).
        noise = rng.standard_normal(n).astype(np.float32)
        puff = _moving_avg(noise, 26)
        thump = np.exp(-t * 95.0) * np.sin(2.0 * np.pi * 115.0 * t * np.exp(-t * 14.0))
        env = np.exp(-t * 70.0) * (1.0 - np.exp(-t * 900.0))
        mono = (0.72 * thump + 0.45 * puff * env)
        mono = mono / (float(np.max(np.abs(mono))) + 1e-6) * 0.60
        return np.stack([mono, mono], axis=1)

    if kind == "tick_click":
        dur = 0.022
        n = int(SR * dur)
        t = np.linspace(0.0, dur, n, dtype=np.float32)
        noise = rng.standard_normal(n).astype(np.float32)
        click = _moving_avg(noise, 2) - _moving_avg(noise, 8)
        env = np.exp(-t * 360.0) * (1.0 - np.exp(-t * 2500.0))
        mono = click * env
        mono = mono / (float(np.max(np.abs(mono))) + 1e-6) * 0.48
        return np.stack([mono, mono], axis=1)

    if kind == "steam_hiss":
        dur = 0.72
        n = int(SR * dur)
        t = np.linspace(0.0, 1.0, n, dtype=np.float32)
        noise = rng.standard_normal(n).astype(np.float32)
        # Crisp hiss (difference of fast moving averages) — non-musical vapor.
        hiss = noise - _moving_avg(noise, 14)
        env = np.minimum(1.0, t / 0.14) * np.exp(-((t - 0.14).clip(0.0) * 2.4))
        env *= np.minimum(1.0, (1.0 - t) / 0.15)
        sig = hiss * env
        sig = sig / (float(np.max(np.abs(sig))) + 1e-6) * 0.45
        # Subtle decorrelated stereo width.
        noise_r = rng.standard_normal(n).astype(np.float32)
        hiss_r = (noise_r - _moving_avg(noise_r, 14)) * env
        hiss_r = hiss_r / (float(np.max(np.abs(hiss_r))) + 1e-6) * 0.45
        return np.stack([sig, hiss_r], axis=1)

    if kind == "water_plink":
        # 42ms damped hydro-impact transient (rapid unpitched micro-bubble + splash puff, zero melody).
        dur = 0.045
        n = int(SR * dur)
        t = np.linspace(0.0, dur, n, dtype=np.float32)
        noise = rng.standard_normal(n).astype(np.float32)
        splash = (_moving_avg(noise, 4) - _moving_avg(noise, 24)) * np.exp(-t * 140.0)
        # Brief damped transient pulse mimicking meniscus snap without sustained pitch.
        freq_sweep = 480.0 * np.exp(-t * 58.0) + 190.0
        phase = 2.0 * np.pi * np.cumsum(freq_sweep) / float(SR)
        pulse = np.sin(phase) * np.exp(-t * 95.0) * (1.0 - np.exp(-t * 1600.0))
        mono = 0.68 * pulse + 0.48 * splash
        mono = mono / (float(np.max(np.abs(mono))) + 1e-6) * 0.64
        delay = max(1, int(SR * 0.0004))
        right = np.concatenate([np.zeros(delay, dtype=np.float32), mono[:-delay]])
        return np.stack([mono, right], axis=1)

    if kind == "pan_sizzle":
        # 0.95s sizzling skillet steam bed + random multi-crackle pops (decorrelated stereo, non-musical).
        dur = 0.95
        n = int(SR * dur)
        t = np.linspace(0.0, 1.0, n, dtype=np.float32)
        env = np.minimum(1.0, t / 0.06) * np.exp(-((t - 0.06).clip(0.0) * 1.9))
        env *= np.minimum(1.0, (1.0 - t) / 0.14)
        channels = []
        for _ in range(2):
            bed_n = rng.standard_normal(n).astype(np.float32)
            bed = (_moving_avg(bed_n, 2) - _moving_avg(bed_n, 10)) * 0.62
            crackle = np.zeros(n, dtype=np.float32)
            n_pops = int(rng.integers(18, 26))
            pop_len = max(16, int(SR * 0.0022))
            tp = np.linspace(0.0, 1.0, pop_len, dtype=np.float32)
            pop_env = np.exp(-tp * 8.0) * (1.0 - np.exp(-tp * 40.0))
            for _p in range(n_pops):
                pos = int(rng.integers(0, max(1, n - pop_len)))
                amp = float(rng.uniform(0.35, 1.0))
                burst = rng.standard_normal(pop_len).astype(np.float32) * pop_env * amp
                crackle[pos:pos + pop_len] += burst
            sig = (bed + 0.85 * crackle) * env
            sig = sig / (float(np.max(np.abs(sig))) + 1e-6) * 0.50
            channels.append(sig)
        return np.stack(channels, axis=1)

    if kind == "lock_snap":
        c1 = _make_cue("tick_click", seed=seed)
        c2 = _make_cue("soft_pop", seed=seed + 1) * 0.85
        gap = int(SR * 0.055)
        n = max(len(c1), gap + len(c2))
        out = np.zeros((n, 2), dtype=np.float32)
        out[:len(c1)] += c1
        out[gap:gap + len(c2)] += c2
        peak = float(np.max(np.abs(out)) + 1e-6)
        return out / peak * 0.58

    raise ValueError(f"unknown SFX kind: {kind!r}")


def write_wav_stereo(path: str | Path, audio: np.ndarray, sr: int = SR) -> None:
    clipped = np.clip(audio, -0.98, 0.98)
    pcm = (clipped * 32767.0).astype(np.int16)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


def render_sfx_track(events: list[dict], total_duration_s: float,
                     out_path: str | Path, sr: int = SR) -> dict:
    """Render scheduled [{t, kind, gain_db}] non-musical SFX track to stereo WAV."""
    n_total = max(1, int(round(total_duration_s * sr)))
    mix = np.zeros((n_total, 2), dtype=np.float32)
    cache: dict[str, np.ndarray] = {}
    placed = 0
    for idx, ev in enumerate(events):
        t = float(ev.get("t", 0.0))
        kind = str(ev.get("kind", "soft_pop"))
        gain_db = float(ev.get("gain_db", -18.0))
        if t < 0 or t >= total_duration_s:
            continue
        if kind not in cache:
            cache[kind] = _make_cue(kind, seed=100 + idx)
        cue = cache[kind] * (10.0 ** (gain_db / 20.0))
        s0 = int(round(t * sr))
        s1 = min(n_total, s0 + len(cue))
        if s1 > s0:
            mix[s0:s1] += cue[:s1 - s0]
            placed += 1
    peak = float(np.max(np.abs(mix)))
    if peak > 0.89:
        mix *= 0.89 / peak
        peak = 0.89
    write_wav_stereo(out_path, mix, sr=sr)
    return {
        "path": str(out_path),
        "sample_rate": sr,
        "duration_s": round(total_duration_s, 3),
        "events_placed": placed,
        "peak_dbfs": round(20.0 * float(np.log10(peak + 1e-9)), 2),
        "music": False,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="Generate 100% original non-musical procedural SFX timeline WAV (48kHz stereo)."
    )
    ap.add_argument("events_json", help="JSON list of {t, kind, gain_db} or object with 'events'")
    ap.add_argument("--duration", type=float, required=True, help="total track duration in seconds")
    ap.add_argument("-o", "--output", required=True, help="output WAV path")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    try:
        raw = json.loads(Path(args.events_json).read_text(encoding="utf-8"))
        events = raw["events"] if isinstance(raw, dict) else raw
        info = render_sfx_track(events, args.duration, args.output)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(info, ensure_ascii=False, indent=2))
    else:
        print(f"OK: {info['path']} ({info['events_placed']} non-musical SFX, peak={info['peak_dbfs']} dBFS)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
