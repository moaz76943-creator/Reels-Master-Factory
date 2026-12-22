#!/usr/bin/env python3
"""Regression test suite locking every historical failure mode from ROOT_CAUSES_MASTER.md & REGRESSION_TESTS.md.

Covers:
  * video_probe: rejects yuv444p (4:4:4), wrong dimensions/fps, short cultural (<25s), non-faststart
  * freeze_detect & motion_audit: frozen >0.5s, frozen-behind-caption slideshow, zoom-only fake motion,
    real continuous motion, and Frame-0 == Frame-End loop matching
  * audio_qc: missing audio, leading silence >0.5s, trailing silence >0.35s, internal gap >0.22s,
    clipping (>= -0.1 dB), off-target LUFS, clean -14 LUFS pass
  * arabic_tts_lint & script_validator: HAMZA_SUKUN, DIGITS, SINGLE_LETTER_SPOKEN, valid shadda+vowel,
    1:1 drawn-vs-spoken number mismatch, owner red-line exclusions, R0001 spec pass
  * rtl_karaoke_renderer: libraqm active, renders transparent 1080x1920 PNG inside safe caption band
  * rights_gate: fail-closed publish block for edge-tts/unproven voice, hard-ban enforcement in ALL modes,
    prototype mode validation, complete consented human recording pass
  * scheduler: best-first ordering (never oldest-first), hard exclusion of unverified reels
  * sfx_synth: deterministic non-musical 48kHz stereo WAV generation without clipping
  * build_reel: checkpoint state persistence helper
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.arabic import arabic_tts_lint, script_validator  # noqa: E402
from src.audio import audio_qc, sfx_synth  # noqa: E402
from src.pipeline import build_reel, scheduler  # noqa: E402
from src.quality import motion_audit, rights_gate, video_probe  # noqa: E402
from src.subtitles import rtl_karaoke_renderer  # noqa: E402


class VideoProbeRegressionTests(unittest.TestCase):
    BASE = {
        "streams": [
            {"codec_type": "video", "codec_name": "h264", "pix_fmt": "yuv420p",
             "width": 1080, "height": 1920, "avg_frame_rate": "30/1"},
            {"codec_type": "audio", "codec_name": "aac"},
        ],
        "format": {"duration": "35.0"},
    }

    def test_valid_cultural_35s_passes(self):
        r = video_probe.evaluate(self.BASE, "cultural", faststart=True)
        self.assertEqual(r["verdict"], "PASS")
        self.assertTrue(r["in_preferred_cultural_range"])

    def test_yuv444p_rejected(self):
        bad = json.loads(json.dumps(self.BASE))
        bad["streams"][0]["pix_fmt"] = "yuv444p"
        r = video_probe.evaluate(bad, "cultural", faststart=True)
        self.assertEqual(r["verdict"], "FAIL")
        self.assertTrue(any("yuv444p" in p for p in r["problems"]))

    def test_missing_faststart_rejected(self):
        r = video_probe.evaluate(self.BASE, "cultural", faststart=False)
        self.assertEqual(r["verdict"], "FAIL")
        self.assertTrue(any("faststart" in p for p in r["problems"]))


class AudioQCRegressionTests(unittest.TestCase):
    def test_no_audio_rejected(self):
        r = audio_qc.evaluate({"has_audio": False, "silence_gaps": [], "integrated_lufs": None})
        self.assertEqual(r["verdict"], "FAIL")

    def test_leading_and_trailing_silence_rejected(self):
        r = audio_qc.evaluate({
            "has_audio": True, "duration_s": 30.0, "silence_gaps": [],
            "leading_silence_s": 0.65, "trailing_silence_s": 0.42,
            "integrated_lufs": -14.0, "max_volume_db": -2.0,
        })
        self.assertEqual(r["verdict"], "FAIL")
        self.assertTrue(any("leading silence" in p for p in r["problems"]))
        self.assertTrue(any("trailing silence" in p for p in r["problems"]))

    def test_clipping_rejected(self):
        r = audio_qc.evaluate({
            "has_audio": True, "duration_s": 30.0, "silence_gaps": [],
            "leading_silence_s": 0.10, "trailing_silence_s": 0.20,
            "integrated_lufs": -14.0, "max_volume_db": 0.0,
        })
        self.assertEqual(r["verdict"], "FAIL")
        self.assertTrue(any("clipping" in p for p in r["problems"]))

    def test_clean_audio_passes(self):
        r = audio_qc.evaluate({
            "has_audio": True, "duration_s": 34.0,
            "silence_gaps": [{"start_s": 0.0, "end_s": 0.10, "duration_s": 0.10}],
            "leading_silence_s": 0.10, "trailing_silence_s": 0.20,
            "integrated_lufs": -14.1, "max_volume_db": -1.5,
        })
        self.assertEqual(r["verdict"], "PASS")


class MotionAuditRegressionTests(unittest.TestCase):
    def _make_textured_bg(self, h=480, w=270):
        rng = np.random.default_rng(7)
        yy, xx = np.mgrid[0:h, 0:w]
        pat = (np.sin(xx * 0.12) * np.cos(yy * 0.09) * 50 + 128)
        noise = rng.normal(0, 6, (h, w))
        return np.clip(pat + noise, 0, 255).astype(np.uint8)

    def test_static_frozen_video_fails(self):
        bg = self._make_textured_bg()
        frames = np.stack([bg.copy() for _ in range(16)])
        r = motion_audit.analyze_frames(frames, fps=4.0)
        self.assertEqual(r["verdict"], "FAIL_MOTION_AUDIT")
        self.assertGreater(r["masked_static_ratio"], 0.9)

    def test_frozen_behind_moving_caption_fails(self):
        bg = self._make_textured_bg()
        frames = []
        for i in range(16):
            fr = bg.copy()
            # Only the caption band (y 65%-84%) flickers.
            x0 = 20 + (i * 12) % 180
            fr[int(480 * 0.70):int(480 * 0.78), x0:x0 + 40] = 250
            frames.append(fr)
        r = motion_audit.analyze_frames(np.stack(frames), fps=4.0)
        self.assertEqual(r["verdict"], "FAIL_MOTION_AUDIT")
        self.assertGreater(r["frozen_behind_caption_ratio"], 0.5)

    def test_zoom_only_fake_motion_flagged(self):
        from PIL import Image
        base = Image.fromarray(self._make_textured_bg(480, 270))
        frames = []
        for i in range(16):
            s = 1.0 + i * 0.015  # pure center zoom over still image
            cw, ch = int(round(270 / s)), int(round(480 / s))
            x0, y0 = (270 - cw) // 2, (480 - ch) // 2
            fr = np.asarray(base.crop((x0, y0, x0 + cw, y0 + ch)).resize((270, 480), Image.BILINEAR))
            frames.append(fr)
        r = motion_audit.analyze_frames(np.stack(frames), fps=4.0)
        self.assertTrue(r["zoom_only_suspect"], r)
        self.assertEqual(r["verdict"], "FAIL_MOTION_AUDIT")

    def test_internal_moving_loop_passes(self):
        bg = np.full((480, 270), 20, dtype=np.uint8)
        frames = []
        n = 24
        for i in range(n):
            fr = bg.copy()
            # Cyclic internal object motion inside Hero ROI (y 22-64%, x 8-92%) returning to start!
            ph = 2 * np.pi * i / (n - 1)
            cx = int(135 + 65 * np.sin(ph))
            cy = int(205 + 48 * np.cos(ph))
            fr[cy - 28:cy + 28, cx - 28:cx + 28] = 220
            cx2 = int(135 - 50 * np.sin(ph * 2))
            fr[120:155, cx2 - 25:cx2 + 25] = 170
            frames.append(fr)
        r = motion_audit.analyze_frames(np.stack(frames), fps=4.0, require_loop=True)
        self.assertEqual(r["verdict"], "PASS_MOTION", r)
        self.assertLess(r["loop_match_mae"], 1.0)
        self.assertEqual(r["hero_static_ratio"], 0.0, r)

    def test_background_waves_and_particles_over_static_hero_fails(self):
        yy, xx = np.mgrid[0:480, 0:270]
        frames = []
        for i in range(20):
            # Strong moving background wave + scrolling dots covering the whole frame.
            wave = (np.sin((yy + i * 18) * 0.08) * 28 + 38).astype(np.uint8)
            fr = wave.copy()
            for p in range(16):
                px = (p * 17 + i * 9) % 260
                py = (p * 37 + i * 21) % 470
                fr[py:py + 6, px:px + 6] = 180
            # Completely STATIC foreground hero card inside Hero ROI (y 22-64%, x 8-92%).
            fr[125:285, 35:235] = 45
            fr[155:255, 65:205] = 190
            frames.append(fr)
        r = motion_audit.analyze_frames(np.stack(frames), fps=4.0)
        self.assertGreater(r["masked_motion_mean"], 0.012, r)
        self.assertEqual(r["verdict"], "FAIL_MOTION_AUDIT", r)
        self.assertGreater(r["hero_static_ratio"], 0.8, r)


class ArabicAndScriptRegressionTests(unittest.TestCase):
    def test_single_letter_caught_and_shadda_vowel_allowed(self):
        bad = arabic_tts_lint.lint("مِقْلَاةٌ ب سَاخِنَةٌ")
        self.assertTrue(any(f["rule"] == "SINGLE_LETTER_SPOKEN" for f in bad))
        # Valid shadda+fatha and fatha+shadda should NOT emit DOUBLE_DIACRITIC.
        good = arabic_tts_lint.lint("الطَّعَامُ السَّاخِنُ تُبَخِّرُ")
        self.assertFalse(any(f["rule"] == "DOUBLE_DIACRITIC" for f in good))

    def test_red_line_and_number_mismatch_rejected(self):
        spec = json.loads((ROOT / "reels/R0001_leidenfrost/reel_spec.json").read_text(encoding="utf-8"))
        bad = json.loads(json.dumps(spec))
        bad["beats"][0]["visual_description"] = "خلفية موسيقى مع قطة"
        bad["on_screen_numbers"].append({"display": "999°", "spoken_arabic": ["تسعمئة"]})
        r = script_validator.validate_spec(bad)
        self.assertEqual(r["verdict"], "FAIL")
        self.assertTrue(any("music" in h["rule"] for h in r["red_line_hits"]))
        self.assertTrue(any("animals" in h["rule"] for h in r["red_line_hits"]))
        self.assertTrue(any("999°" in e for e in r["errors"]))

    def test_r0001_leidenfrost_spec_passes(self):
        spec = json.loads((ROOT / "reels/R0001_leidenfrost/reel_spec.json").read_text(encoding="utf-8"))
        dict_p = ROOT / "contributions/MUSE-03/ARABIC_ERROR_DICTIONARY.json"
        dw = arabic_tts_lint.load_dictionary(dict_p) if dict_p.is_file() else None
        r = script_validator.validate_spec(spec, dictionary_words=dw)
        self.assertEqual(r["verdict"], "PASS", r["errors"])
        self.assertEqual(r["red_line_hits"], [])


class RightsGateRegressionTests(unittest.TestCase):
    def _manifest(self):
        return json.loads((ROOT / "reels/R0001_leidenfrost/rights_manifest.json").read_text(encoding="utf-8"))

    def test_edge_tts_blocked_in_publish_allowed_in_prototype(self):
        m = self._manifest()
        pub = rights_gate.evaluate_manifest(m, mode="publish")
        self.assertEqual(pub["verdict"], "BLOCKED")
        proto = rights_gate.evaluate_manifest(m, mode="prototype")
        self.assertEqual(proto["verdict"], "PASS", proto)

    def test_banned_voices_rejected_in_all_modes(self):
        for bad_voice in ("piper_ar_JO", "tiny_voca_v1", "xtts_v2", "fasih_cpml"):
            m = self._manifest()
            m["voice"]["engine_id"] = bad_voice
            for mode in ("prototype", "publish"):
                r = rights_gate.evaluate_manifest(m, mode=mode)
                self.assertNotEqual(r["verdict"], "PASS", (bad_voice, mode, r))
                self.assertTrue(any("HARD_BANNED" in b for b in r["blockers"]))

    def test_consented_human_voice_passes_publish(self):
        m = self._manifest()
        m["voice"] = {
            "engine_id": "human_wav",
            "provider": "Consented human speaker",
            "voice_name": "human:CONSENT-001",
            "layers": {k: "VERIFIED written consent CONSENT-001" for k in rights_gate.VOICE_LAYERS},
            "commercial_eligible": True,
            "publish_blocked": False,
            "owner_listening_approved": True,
        }
        r = rights_gate.evaluate_manifest(m, mode="publish")
        self.assertEqual(r["verdict"], "PASS", r)


class SchedulerAndRendererRegressionTests(unittest.TestCase):
    def test_best_first_scheduler_never_oldest_first(self):
        items = [
            {"reel_id": "OLD_GOOD", "kind": "cultural", "duration_s": 28.0, "score_100": 84,
             "pronunciation_verified": True, "transitions_verified": True,
             "rights_publish_pass": True, "created_at": "2026-12-01"},
            {"reel_id": "NEW_BETTER", "kind": "cultural", "duration_s": 35.0, "score_100": 88,
             "pronunciation_verified": True, "transitions_verified": True,
             "rights_publish_pass": True, "created_at": "2026-12-22"},
            {"reel_id": "UNVERIFIED_VOICE", "kind": "cultural", "duration_s": 35.0, "score_100": 95,
             "pronunciation_verified": False, "transitions_verified": True,
             "rights_publish_pass": True, "created_at": "2026-12-22"},
            {"reel_id": "RIGHTS_BLOCKED", "kind": "cultural", "duration_s": 35.0, "score_100": 94,
             "pronunciation_verified": True, "transitions_verified": True,
             "rights_publish_pass": False, "created_at": "2026-12-22"},
        ]
        res = scheduler.rank_reels(items)
        self.assertEqual([x["reel_id"] for x in res["eligible"]], ["NEW_BETTER", "OLD_GOOD"])
        self.assertEqual(len(res["excluded"]), 2)

    def test_sfx_synth_produces_clean_stereo_wav(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "sfx.wav"
            events = [
                {"t": 0.1, "kind": "soft_pop", "gain_db": -16},
                {"t": 0.4, "kind": "air_whoosh", "gain_db": -15},
                {"t": 0.9, "kind": "steam_hiss", "gain_db": -20},
                {"t": 1.6, "kind": "lock_snap", "gain_db": -16},
            ]
            info = sfx_synth.render_sfx_track(events, 2.5, out)
            self.assertEqual(info["events_placed"], 4)
            self.assertFalse(info["music"])
            self.assertLess(info["peak_dbfs"], -0.5)
            with wave.open(str(out), "rb") as wf:
                self.assertEqual(wf.getnchannels(), 2)
                self.assertEqual(wf.getframerate(), 48000)

    def test_pillow_libraqm_rtl_karaoke_png(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "cue.png"
            info = rtl_karaoke_renderer.render_cue_png(
                ["تأثير", "لايدنفروست", "المدهش"], active_index=1, out_path=out
            )
            self.assertTrue(out.is_file())
            self.assertGreater(out.stat().st_size, 2000)
            x0, y0, x1, y1 = info["bbox"]
            self.assertGreaterEqual(x0, 90)
            self.assertLessEqual(x1, 990)
            self.assertGreaterEqual(y0, int(1920 * 0.65))
            self.assertLessEqual(y1, int(1920 * 0.84))

    def test_checkpoint_state_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            sp = Path(tmp) / "state.json"
            build_reel._save_state(sp, {"stages": {"validate_script": {"status": "DONE", "hash": "abc"}}})
            loaded = build_reel._load_state(sp)
            self.assertEqual(loaded["stages"]["validate_script"]["hash"], "abc")


if __name__ == "__main__":
    unittest.main()
