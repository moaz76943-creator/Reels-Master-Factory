#!/usr/bin/env python3
"""Unit tests for the factory tools. Stdlib unittest only (no pytest needed).

Run from the repository root:
    python3 -m unittest discover -s tests -v

All data is synthetic and built inside the tests. Fake secret shapes are
assembled by concatenation so this file itself stays clean under
scripts/secret_scan.py. The video_probe test generates a real sample with
scripts/make_synthetic_sample.py when ffmpeg is available and is skipped
(with the reason shown) otherwise.
"""
from __future__ import annotations

import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def load(name: str, relpath: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / relpath)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


scorecard = load("scorecard_validator", "src/quality/scorecard_validator.py")
subtitle = load("subtitle_check", "src/subtitles/subtitle_check.py")
arabic_lint = load("arabic_tts_lint", "src/arabic/arabic_tts_lint.py")
secret_scan = load("secret_scan", "scripts/secret_scan.py")
registry = load("validate_registry", "scripts/validate_registry.py")
video_probe = load("video_probe", "src/quality/video_probe.py")
freeze = load("freeze_detect", "src/quality/freeze_detect.py")
audio_qc = load("audio_qc", "src/audio/audio_qc.py")
critic = load("critic_scene_check", "src/quality/critic_scene_check.py")


def full_scores(value=90):
    return {k: value for k in scorecard.SECTION_KEYS}


class ScorecardTests(unittest.TestCase):
    def test_thirty_sections(self):
        self.assertEqual(len(scorecard.SECTIONS), 30)
        self.assertEqual(len(set(scorecard.SECTION_KEYS)), 30)

    def test_all_above_80_accepts(self):
        r = scorecard.validate({"scores": full_scores(85)})
        self.assertEqual(r["verdict"], "ACCEPT")

    def test_boundary_80_is_rework_not_pass(self):
        scores = full_scores(95)
        scores["hook_strength"] = 80
        r = scorecard.validate({"scores": scores})
        self.assertEqual(r["verdict"], "REWORK")
        self.assertEqual(r["rework_sections"], ["hook_strength"])

    def test_one_69_rejects_despite_high_mean(self):
        scores = full_scores(99)
        scores["voice_pronunciation"] = 69
        r = scorecard.validate({"scores": scores})
        self.assertEqual(r["verdict"], "REJECT")
        self.assertGreater(r["mean_score_info_only"], 95)  # mean cannot save it

    def test_red_line_rejects_outright(self):
        r = scorecard.validate({"scores": full_scores(100),
                                "red_line_violations": ["music present"]})
        self.assertEqual(r["verdict"], "REJECT_RED_LINE")

    def test_missing_section_rejects(self):
        scores = full_scores()
        del scores["seamless_loop"]
        r = scorecard.validate({"scores": scores})
        self.assertEqual(r["verdict"], "REJECT")
        self.assertTrue(any("missing" in p for p in r["problems"]))


class SubtitleTests(unittest.TestCase):
    GOOD = [{"text": "معلومة اليوم", "start": 0.0, "end": 0.9},
            {"text": "قلبك ينبض", "start": 1.0, "end": 1.9},
            {"text": "طوال اليوم", "start": 2.0, "end": 2.9}]

    def test_good_karaoke_passes(self):
        self.assertEqual(subtitle.check(self.GOOD)["verdict"], "PASS")

    def test_overlap_and_gap_flagged(self):
        bad = [dict(self.GOOD[0]), {"text": "قلبك ينبض", "start": 0.5, "end": 1.4},
               {"text": "طوال اليوم", "start": 3.0, "end": 3.9}]
        r = subtitle.check(bad)
        self.assertEqual(r["verdict"], "FAIL")
        self.assertTrue(any("overlaps" in p for p in r["problems"]))
        self.assertTrue(any("gap" in p for p in r["problems"]))

    def test_word_count_rule(self):
        bad = [{"text": "كلمة واحدة فقط هنا الآن", "start": 0.0, "end": 1.0}]
        r = subtitle.check(bad)
        self.assertTrue(any("words" in p for p in r["problems"]))

    def test_edge_tts_ticks_normalised(self):
        cues = subtitle.normalise_json(
            {"words": [{"text": "معلومة اليوم", "offset": 0, "duration": 9_000_000},
                       {"text": "أن قلبك", "offset": 10_000_000,
                        "duration": 9_000_000}]})
        self.assertAlmostEqual(cues[1]["start"], 1.0)
        self.assertEqual(subtitle.check(cues)["verdict"], "PASS")

    def test_srt_parsing(self):
        text = ("1\n00:00:00,000 --> 00:00:00,900\nمعلومة اليوم\n\n"
                "2\n00:00:01,000 --> 00:00:01,900\nقلبك ينبض\n")
        cues = subtitle.parse_srt(text)
        self.assertEqual(len(cues), 2)
        self.assertEqual(subtitle.check(cues)["verdict"], "PASS")


class ArabicLintTests(unittest.TestCase):
    def test_clean_vocalised_text_passes(self):
        findings = arabic_lint.lint("هَلْ تَعْلَمُ أَنَّ قَلْبَكَ يَنْبِضُ طَوَالَ الْيَوْمِ؟")
        self.assertEqual([f for f in findings if f["severity"] == "error"], [])

    def test_digits_are_error(self):
        findings = arabic_lint.lint("ينبض القلب 100 مرة")
        self.assertIn("DIGITS", [f["rule"] for f in findings])

    def test_hamza_sukun_trap(self):
        findings = arabic_lint.lint("شيءْ ما")
        self.assertIn("HAMZA_SUKUN", [f["rule"] for f in findings])

    def test_final_sukun_before_punctuation(self):
        findings = arabic_lint.lint("انتهى الْكَلَامْ.")
        self.assertIn("FINAL_SUKUN_PUNCT", [f["rule"] for f in findings])


class SecretScanTests(unittest.TestCase):
    def test_clean_text(self):
        self.assertEqual(secret_scan.scan_text("nothing sensitive here\n"), [])

    def test_email_detected(self):
        fake = "someone" + "@" + "example.invalid"
        rules = [f["rule"] for f in secret_scan.scan_text(f"contact {fake}")]
        self.assertIn("EMAIL", rules)

    def test_api_key_shape_detected(self):
        fake = "sk-" + "A" * 24
        rules = [f["rule"] for f in secret_scan.scan_text(f"key {fake}")]
        self.assertIn("API_KEY_PREFIX", rules)

    def test_personal_path_detected(self):
        fake = "/" + "home" + "/" + "someuser" + "/project/file.py"
        rules = [f["rule"] for f in secret_scan.scan_text(fake)]
        self.assertIn("PERSONAL_PATH", rules)


class RegistryTests(unittest.TestCase):
    @staticmethod
    def _tool(name, **over):
        tool = {f: "x" for f in registry.REQUIRED_FIELDS}
        tool.update(name=name, category="animation",
                    classification="RESEARCH_ONLY")
        tool.update(over)
        return tool

    GOOD = {"tools": []}  # filled below (needs registry.REQUIRED_FIELDS)

    def test_valid_registry_with_unknown_warnings(self):
        good = [self._tool("example-animator"),
                self._tool("example-qc", license_code="UNKNOWN",
                           github_url="UNKNOWN")]
        r = registry.validate({"tools": good})
        self.assertEqual(r["verdict"], "PASS")
        self.assertEqual(len(r["warnings"]), 2)  # UNKNOWN tolerated, reported

    def test_missing_field_is_error(self):
        bad = {"tools": [{"name": "x", "category": "audio"}]}
        r = registry.validate(bad)
        self.assertEqual(r["verdict"], "FAIL")
        self.assertTrue(any("missing required field" in e for e in r["errors"]))

    def test_duplicate_name_is_error(self):
        tool = self._tool("dup")
        r = registry.validate([tool, dict(tool)])
        self.assertEqual(r["verdict"], "FAIL")

    def test_invalid_classification_is_error(self):
        tool = self._tool("x", classification="brand-new-idea")
        r = registry.validate([tool])
        self.assertEqual(r["verdict"], "FAIL")
        self.assertTrue(any("invalid classification" in e for e in r["errors"]))


class ProbeLogicTests(unittest.TestCase):
    DATA = {"streams": [
                {"codec_type": "video", "codec_name": "h264",
                 "width": 1080, "height": 1920, "avg_frame_rate": "30/1"},
                {"codec_type": "audio", "codec_name": "aac"}],
            "format": {"duration": "32.5"}}

    def test_spec_pass(self):
        self.assertEqual(video_probe.evaluate(self.DATA, "cultural")["verdict"],
                         "PASS")

    def test_short_cultural_fails_but_language_passes(self):
        data = json.loads(json.dumps(self.DATA))
        data["format"]["duration"] = "12.0"
        self.assertEqual(video_probe.evaluate(data, "cultural")["verdict"], "FAIL")
        self.assertEqual(video_probe.evaluate(data, "language")["verdict"], "PASS")

    def test_wrong_dimensions_fail(self):
        data = json.loads(json.dumps(self.DATA))
        data["streams"][0]["width"] = 720
        self.assertEqual(video_probe.evaluate(data)["verdict"], "FAIL")


class LogParserTests(unittest.TestCase):
    def test_freeze_log_parsing(self):
        log = ("[freezedetect] lavfi.freezedetect.freeze_start: 1.5\n"
               "[freezedetect] lavfi.freezedetect.freeze_end: 4.0\n"
               "[freezedetect] lavfi.freezedetect.freeze_duration: 2.5\n")
        segs = freeze.parse_freeze_log(log)
        self.assertEqual(segs, [{"start_s": 1.5, "end_s": 4.0,
                                 "duration_s": 2.5}])

    def test_silence_log_and_loudness_judgement(self):
        log = ("[silencedetect] silence_start: 2.0\n"
               "[silencedetect] silence_end: 2.5 | silence_duration: 0.5\n")
        gaps = audio_qc.parse_silence_log(log)
        r = audio_qc.evaluate({"silence_gaps": gaps, "integrated_lufs": -14.2})
        self.assertEqual(r["verdict"], "FAIL")  # 0.5s gap > 0.22s
        r = audio_qc.evaluate({"silence_gaps": [], "integrated_lufs": -20.0})
        self.assertEqual(r["verdict"], "FAIL")  # too quiet
        r = audio_qc.evaluate({"silence_gaps": [], "integrated_lufs": -14.0})
        self.assertEqual(r["verdict"], "PASS")

    def test_critic_shots_from_cuts(self):
        shots = critic.shots_from_cuts([2.5, 5.0], 12.0)
        self.assertEqual(len(shots), 3)
        self.assertTrue(shots[-1]["flag_long_shot"])  # 7s tail flagged
        report = critic.summarise(shots, 12.0, "test")
        self.assertEqual(report["verdict"], "FLAG_VERIFY_MOTION")


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),
                     "ffmpeg/ffprobe not available")
class SyntheticSampleIntegrationTests(unittest.TestCase):
    def test_generated_sample_matches_spec(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = str(Path(tmp) / "sample.mp4")
            proc = subprocess.run(
                [sys.executable, str(ROOT / "scripts/make_synthetic_sample.py"),
                 "-o", out, "--duration", "12"],
                capture_output=True, text=True)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            result = video_probe.evaluate(video_probe.probe(out), "language")
            self.assertEqual(result["verdict"], "PASS", result)
            self.assertEqual((result["width"], result["height"]), (1080, 1920))
            # Real motion: no freeze of 1s or longer.
            self.assertEqual(freeze.detect(out), [])


if __name__ == "__main__":
    unittest.main()
