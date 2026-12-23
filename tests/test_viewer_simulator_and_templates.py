#!/usr/bin/env python3
"""Tests for harsh 4-persona viewer simulator, 4 reusable templates, scaffolder, and new studio engines."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts import init_reel_from_template  # noqa: E402
from src.arabic import script_validator  # noqa: E402
from src.quality import viewer_simulator  # noqa: E402
from src.visual.engines import editorial_studio, threejs_studio  # noqa: E402


class TestViewerSimulatorAndTemplates(unittest.TestCase):
    def test_viewer_simulator_rejects_old_r0001_script_and_dark_void_frames(self) -> None:
        old_spec = json.loads((ROOT / "reels" / "R0001_leidenfrost_v2" / "reel_spec.json").read_text(encoding="utf-8"))
        sa = viewer_simulator.audit_script_engagement(old_spec)
        self.assertLess(sa["script_score"], 50.0)
        self.assertEqual(sa["boredom_risk"], "CRITICAL")
        codes = {f["code"] for f in sa["flags"]}
        self.assertIn("DRY_NUMBERS_IN_OPENING", codes)
        self.assertIn("ACADEMIC_TEXTBOOK_PHRASE", codes)

        # Synthetic dark void + identical blob frames must trigger EMPTY_VOID_SYNDROME & REPETITIVE_VISUAL_WORLD.
        dark_frames = np.full((6, 320, 180, 3), 0.08, dtype=np.float32)
        dark_frames[:, 120:200, 60:120, :] = 0.55
        va = viewer_simulator.audit_visual_frames(dark_frames, sample_fps=0.2)
        v_codes = {f["code"] for f in va["flags"]}
        self.assertIn("EMPTY_VOID_SYNDROME", v_codes)
        self.assertIn("LOW_GEOMETRY_BLOB_ART", v_codes)
        self.assertIn("REPETITIVE_VISUAL_WORLD", v_codes)

        sim = viewer_simulator.simulate_mobile_retention(spec=old_spec)
        self.assertEqual(sim["verdict"], "REJECT_BORING_OR_UGLY")
        self.assertEqual(sim["real_audience"], "UNKNOWN")

    def test_viewer_simulator_rewards_punchy_script_and_diverse_rich_frames(self) -> None:
        good_spec = json.loads((ROOT / "templates" / "reels" / "T04_editorial_story" / "reel_spec.json").read_text(encoding="utf-8"))
        sa = viewer_simulator.audit_script_engagement(good_spec)
        self.assertGreaterEqual(sa["script_score"], 85.0)
        self.assertEqual(sa["boredom_risk"], "LOW")

        # Build 6 colorful, richly patterned distinct frames.
        rng = np.random.default_rng(7)
        palettes = [
            (0.95, 0.55, 0.20),
            (0.12, 0.35, 0.78),
            (0.08, 0.68, 0.65),
            (0.92, 0.32, 0.36),
            (0.16, 0.78, 0.42),
            (0.88, 0.70, 0.14),
        ]
        frames = []
        for idx, col in enumerate(palettes):
            f = np.zeros((320, 180, 3), dtype=np.float32)
            f[:, :, 0], f[:, :, 1], f[:, :, 2] = col
            # Add sharp geometric checker bands for high detail density & contrast.
            y0 = (idx * 35) % 180
            f[y0:y0 + 100:10, :, :] = 0.08
            f[:, (idx * 25) % 120:(idx * 25) % 120 + 60:8, :] = 0.96
            f += rng.normal(0.0, 0.03, size=f.shape).astype(np.float32)
            frames.append(np.clip(f, 0.0, 1.0))
        va = viewer_simulator.audit_visual_frames(np.stack(frames, axis=0), sample_fps=0.2)
        self.assertGreaterEqual(va["visual_score"], 85.0)
        self.assertLess(va["metrics"]["dead_void_ratio"], 0.20)

    def test_all_four_templates_validate_and_scaffolder_works(self) -> None:
        templates = [
            "T01_3d_cutaway_machine",
            "T02_3d_ab_experiment",
            "T03_3d_micro_plunge",
            "T04_editorial_story",
        ]
        for tid in templates:
            spec_p = ROOT / "templates" / "reels" / tid / "reel_spec.json"
            bp_p = ROOT / "templates" / "reels" / tid / "blueprint.json"
            rm_p = ROOT / "templates" / "reels" / tid / "rights_manifest.json"
            self.assertTrue(spec_p.is_file(), tid)
            self.assertTrue(bp_p.is_file(), tid)
            self.assertTrue(rm_p.is_file(), tid)
            spec = json.loads(spec_p.read_text(encoding="utf-8"))
            val = script_validator.validate_spec(spec)
            self.assertEqual(val["verdict"], "PASS", f"{tid} errors: {val['errors']}")
            self.assertEqual(val["red_line_hits"], [])
            sim = viewer_simulator.audit_script_engagement(spec)
            self.assertGreaterEqual(sim["script_score"], 80.0, tid)

        with tempfile.TemporaryDirectory() as tmp:
            res = init_reel_from_template.scaffold_reel(
                "T01_3d_cutaway_machine",
                "R9999_smoke_test",
                title="تجربة القالب",
                topic="فحص سريع",
                dest_root=Path(tmp),
            )
            self.assertEqual(res["script_verdict"], "PASS")
            self.assertGreaterEqual(res["viewer_script_score"], 80.0)
            self.assertTrue((Path(tmp) / "R9999_smoke_test" / "blueprint.json").is_file())

    def test_threejs_and_editorial_still_smoke_font_and_no_void(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            t1_out = Path(tmp) / "t01"
            r1 = threejs_studio.render_stills(
                [1.0],
                t1_out,
                scene_module="src/visual/templates/t01_cutaway_machine.js",
                blueprint_json=ROOT / "templates/reels/T01_3d_cutaway_machine/blueprint.json",
                spec_json=ROOT / "templates/reels/T01_3d_cutaway_machine/reel_spec.json",
            )
            self.assertTrue(r1["font_loaded"])
            with Image.open(r1["stills"][0]) as im:
                self.assertEqual(im.size, (1080, 1920))
            v1 = viewer_simulator.audit_stills_craft(r1["stills"])
            self.assertLess(v1["metrics"]["dead_void_ratio"], 0.25)

            t4_out = Path(tmp) / "t04"
            r4 = editorial_studio.render_stills(
                [1.0],
                t4_out,
                scene_module="src/visual/templates/t04_editorial_story.js",
                blueprint_json=ROOT / "templates/reels/T04_editorial_story/blueprint.json",
                spec_json=ROOT / "templates/reels/T04_editorial_story/reel_spec.json",
            )
            self.assertTrue(r4["font_loaded"])
            with Image.open(r4["stills"][0]) as im:
                self.assertEqual(im.size, (1080, 1920))
            v4 = viewer_simulator.audit_stills_craft(r4["stills"])
            self.assertLess(v4["metrics"]["dead_void_ratio"], 0.25)

    def test_mcp_simulate_viewer_review_tool(self) -> None:
        server = ROOT / "src" / "mcp" / "factory_mcp_server.py"
        old_spec_path = str(ROOT / "reels" / "R0001_leidenfrost_v2" / "reel_spec.json")
        line_in = json.dumps({
            "jsonrpc": "2.0",
            "id": 99,
            "method": "tools/call",
            "params": {
                "name": "simulate_viewer_review",
                "arguments": {"spec_path": old_spec_path},
            },
        }) + "\n"
        res = subprocess.run(
            [sys.executable, str(server)],
            input=line_in,
            text=True,
            capture_output=True,
            timeout=15,
            check=True,
        )
        payload = json.loads(res.stdout.strip())
        self.assertFalse(payload["result"]["isError"])
        data = json.loads(payload["result"]["content"][0]["text"])
        self.assertEqual(data["verdict"], "REJECT_BORING_OR_UGLY")
        self.assertEqual(data["real_audience"], "UNKNOWN")


if __name__ == "__main__":
    unittest.main()
