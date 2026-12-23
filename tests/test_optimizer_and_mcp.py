#!/usr/bin/env python3
"""Unit and integration tests for Bayesian MAP-Elites optimizer and local stdio MCP server."""
from __future__ import annotations

import json
import math
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.optimizer import recipe_simulator  # noqa: E402


class TestOptimizerAndMcp(unittest.TestCase):
    def test_vectorized_simulation_enforces_zero_red_lines_and_engine_compatibility(self) -> None:
        report = recipe_simulator.simulate_recipes(
            n_samples=100_000,
            mode="publish",
            budget_min=12.0,
            top_exploit=10,
            top_explore=5,
            seed=7,
        )
        self.assertLess(report["performance"]["wall_time_s"], 3.0)
        self.assertEqual(report["search_space"]["red_line_schema_hits"], 0)
        self.assertEqual(report["filtering"]["rejected"]["red_line_violations"], 0)
        self.assertGreater(report["filtering"]["feasible"], 0)
        self.assertGreater(report["filtering"]["rejected"]["over_cpu_budget"], 0)
        self.assertGreater(report["filtering"]["rejected"]["non_commercial_voice"], 0)
        self.assertGreater(report["filtering"]["rejected"]["engine_style_incompatible"], 0)
        self.assertGreater(report["filtering"]["rejected"]["craft_slop_rejected"], 0)

        # Verify rejected counts + feasible == total sampled (mutually exclusive accounting).
        rej_sum = sum(report["filtering"]["rejected"].values())
        self.assertEqual(report["filtering"]["feasible"] + rej_sum, 100_000)

        catalog = json.loads((ROOT / "registry" / "style_catalog.json").read_text(encoding="utf-8"))
        allowed_map = {s["id"]: set(s["engines"]) for s in catalog["styles"]}
        space = json.loads((ROOT / "registry" / "recipe_space.json").read_text(encoding="utf-8"))
        comm_map = space["dimensions"]["voice_backend"]["commercial_eligible"]

        for cand in report["top_exploit_champions"] + report["top_explore_probes"]:
            r = cand["recipe"]
            self.assertIn(r["visual_engine"], allowed_map[r["primary_style"]])
            self.assertTrue(comm_map[r["voice_backend"]])
            self.assertLessEqual(cand["est_cpu_render_min"], 12.0)
            self.assertNotEqual(r["camera_language"], "static_pan_trap")
            self.assertNotEqual(r["pacing_profile"], "stagnant_opening")
            self.assertNotEqual(r["overlay_density"], "card_heavy_dashboard")

    def test_bayesian_uncertainty_higher_on_unseen_niches_and_cold_start_honest(self) -> None:
        # 1. Real seeded ledger has 0 real audience rows -> strictly COLD_START_UNVERIFIED.
        report_cold = recipe_simulator.simulate_recipes(n_samples=20_000, mode="publish", seed=11)
        self.assertEqual(report_cold["audience_calibration"], "COLD_START_UNVERIFIED")
        self.assertEqual(report_cold["bayesian_heads"]["head_b_audience"]["n_obs"], 0)
        self.assertTrue(any("AUDIENCE_COLD_START_UNVERIFIED" in w for w in report_cold["warnings"]))

        # 2. Epistemic uncertainty sigma_craft must be strictly higher on unseen style vs cinematic_3d.
        space = json.loads((ROOT / "registry" / "recipe_space.json").read_text(encoding="utf-8"))
        catalog = json.loads((ROOT / "registry" / "style_catalog.json").read_text(encoding="utf-8"))
        schema = recipe_simulator.SpaceSchema(space, catalog=catalog)
        rows = recipe_simulator.load_ledger(recipe_simulator.DEFAULT_LEDGER)

        import numpy as np

        X_list, y_list = [], []
        for row in rows:
            if row.get("craft_score") is not None:
                v = schema.encode_recipe(row["recipe"])
                if v is not None:
                    X_list.append(v)
                    y_list.append(float(row["craft_score"]))
        w0 = schema.build_prior_vector(float(space["baseline_craft_intercept"]), use_craft_priors=True)
        head_a = recipe_simulator.BayesianRidgeHead.fit(
            np.vstack(X_list), np.array(y_list), w0,
            lam=float(space["prior_ridge_lambda"]),
            prior_sigma=float(space["baseline_craft_noise_sigma"]),
            status="CALIBRATED_CRAFT",
        )
        seen_recipe = dict(rows[6]["recipe"])  # R0001_v3_cinema (cinematic_3d)
        unseen_recipe = dict(seen_recipe)
        unseen_recipe["primary_style"] = "mechanical_cutaway"
        unseen_recipe["hook_type"] = "counterintuitive_test"
        unseen_recipe["camera_language"] = "locked_cross_section"

        _, sig_seen = head_a.predict_single(schema.encode_recipe(seen_recipe))
        _, sig_unseen = head_a.predict_single(schema.encode_recipe(unseen_recipe))
        self.assertGreater(sig_unseen, sig_seen)

        # 3. Adding 12 synthetic real-format audience rows in a TEMP ledger activates Head B.
        with tempfile.TemporaryDirectory() as tmp:
            tmp_ledger = Path(tmp) / "recipe_ledger.jsonl"
            shutil.copyfile(recipe_simulator.DEFAULT_LEDGER, tmp_ledger)
            for i in range(12):
                recipe_simulator.append_ledger_entry(
                    tmp_ledger,
                    {
                        "run_id": f"SYN_PUB_{i:02d}",
                        "experiment": "TEST_ONLY",
                        "recipe": {
                            "primary_style": "macro_microscopic_journey" if i % 2 == 0 else "mechanical_cutaway",
                            "visual_engine": "webgl_3d",
                            "hook_type": "microscopic_plunge" if i % 2 == 0 else "before_after_cutaway",
                            "camera_language": "scale_plunge_macro" if i % 2 == 0 else "locked_cross_section",
                            "pacing_profile": "beat_locked_varied",
                            "lighting_mood": "dual_temp_rim_amber_cyan",
                            "overlay_density": "minimal_hairline",
                            "sfx_profile": "physics_foley_dense",
                            "voice_backend": "human_wav",
                            "caption_mode": "pillow_karaoke_2_3w",
                            "duration_bucket": "sweet_spot_30_35s",
                            "loop_strategy": "seamless_crane_return",
                        },
                        "cpu_render_min": 8.0,
                        "craft_score": 82.0 + (i % 4),
                        "audience_retention_pct": 68.0 - 12.0 * (i % 2) + i * 0.5,
                        "audience_views": 1000 + i * 100,
                    },
                )
            report_live = recipe_simulator.simulate_recipes(
                n_samples=10_000, mode="publish", seed=13, ledger_path=tmp_ledger
            )
            self.assertEqual(report_live["audience_calibration"], "CALIBRATED_LIVE")
            self.assertEqual(report_live["bayesian_heads"]["head_b_audience"]["n_obs"], 12)
            self.assertIsNotNone(report_live["top_exploit_champions"][0]["audience_mu"])

    def test_map_elites_guarantees_diverse_non_clone_champions(self) -> None:
        report = recipe_simulator.simulate_recipes(
            n_samples=100_000, mode="publish", budget_min=12.0, top_exploit=10, top_explore=5, seed=42
        )
        top = report["top_exploit_champions"]
        self.assertEqual(len(top), 10)
        niches = [(c["primary_style"], c["hook_type"]) for c in top]
        self.assertEqual(len(niches), len(set(niches)), "Top exploit champions must occupy unique niches")

        # Verify novelty strictly penalizes cloning R0001_v2 vs fresh niche.
        clone_hits = [c for c in report["pareto_front"] if c["niche"] == "cinematic_3d x visual_paradox_slomo"]
        fresh_hits = [c for c in top if c["primary_style"] not in ("cinematic_3d", "advanced_motion_graphics")]
        self.assertGreaterEqual(len(fresh_hits), 8)
        for ch in clone_hits:
            self.assertLess(ch["novelty_score"], 0.3)
        for fr in fresh_hits:
            # A brand-new primary_style sharing engine (0.20) + hook (0.25) yields novelty = 0.55.
            self.assertGreaterEqual(fr["novelty_score"], 0.55)

        # Ensure exact clone of R0001_v2 is NOT the #1 recommended champion.
        self.assertNotEqual(top[0]["niche"], "cinematic_3d x visual_paradox_slomo")

    def test_loo_cv_calibration_runs_on_real_seeded_ledger(self) -> None:
        report = recipe_simulator.simulate_recipes(n_samples=5_000, mode="publish", seed=1)
        ha = report["bayesian_heads"]["head_a_craft"]
        self.assertGreaterEqual(ha["n_obs"], 8)
        self.assertIsNotNone(ha["loo_cv_mae"])
        self.assertIsNotNone(ha["loo_cv_rmse"])
        self.assertIsNotNone(ha["loo_cv_spearman_rho"])
        self.assertTrue(math.isfinite(ha["loo_cv_mae"]))
        self.assertTrue(math.isfinite(ha["loo_cv_rmse"]))
        self.assertGreaterEqual(ha["loo_cv_spearman_rho"], -1.0)
        self.assertLessEqual(ha["loo_cv_spearman_rho"], 1.0)
        self.assertEqual(ha["exploration_beta"], 1.35)
        for cand in report["top_exploit_champions"]:
            self.assertLessEqual(cand["craft_ucb"], 100.0)
            self.assertLessEqual(cand["craft_mu"], 100.0)

    def test_mcp_server_stdio_initialize_list_and_tool_calls(self) -> None:
        server = ROOT / "src" / "mcp" / "factory_mcp_server.py"
        spec_path = str(ROOT / "reels" / "R0001_leidenfrost_v2" / "reel_spec.json")
        # 1. Test Content-Length framing end-to-end.
        def encode_cl(obj: dict) -> bytes:
            body = json.dumps(obj).encode("utf-8")
            return f"Content-Length: {len(body)}\r\n\r\n".encode("ascii") + body

        def read_cl(proc: subprocess.Popen[bytes]) -> dict:
            headers = {}
            while True:
                line = proc.stdout.readline()
                if not line:
                    raise AssertionError("MCP server closed stdout unexpectedly")
                if line in (b"\r\n", b"\n"):
                    break
                k, v = line.decode("ascii").split(":", 1)
                headers[k.strip().lower()] = int(v.strip())
            body = proc.stdout.read(headers["content-length"])
            return json.loads(body.decode("utf-8"))

        proc = subprocess.Popen(
            [sys.executable, str(server)],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        try:
            assert proc.stdin and proc.stdout
            proc.stdin.write(encode_cl({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}))
            proc.stdin.flush()
            r1 = read_cl(proc)
            self.assertEqual(r1["result"]["serverInfo"]["name"], "reels-master-factory")

            proc.stdin.write(encode_cl({"jsonrpc": "2.0", "method": "notifications/initialized"}))
            proc.stdin.write(encode_cl({"jsonrpc": "2.0", "id": 2, "method": "tools/list"}))
            proc.stdin.flush()
            r2 = read_cl(proc)
            tool_names = {t["name"] for t in r2["result"]["tools"]}
            self.assertEqual(
                tool_names,
                {
                    "simulate_recipes",
                    "validate_reel_spec",
                    "check_rights_gate",
                    "run_creative_critic",
                    "simulate_viewer_review",
                    "record_experiment",
                    "get_factory_status",
                },
            )

            proc.stdin.write(encode_cl({
                "jsonrpc": "2.0", "id": 3, "method": "tools/call",
                "params": {"name": "get_factory_status", "arguments": {}},
            }))
            proc.stdin.flush()
            r3 = read_cl(proc)
            self.assertFalse(r3["result"]["isError"])
            status_data = json.loads(r3["result"]["content"][0]["text"])
            self.assertEqual(status_data["ledger"]["audience_calibration"], "COLD_START_UNVERIFIED")

            proc.stdin.write(encode_cl({
                "jsonrpc": "2.0", "id": 4, "method": "tools/call",
                "params": {"name": "validate_reel_spec", "arguments": {"spec_path": spec_path, "check_diversity": True}},
            }))
            proc.stdin.flush()
            r4 = read_cl(proc)
            self.assertFalse(r4["result"]["isError"])
            val_data = json.loads(r4["result"]["content"][0]["text"])
            self.assertEqual(val_data["script_validation"]["verdict"], "PASS")

            # check_rights_gate must block banned voice in publish mode.
            bad_manifest = {
                "reel_id": "BAD_TEST",
                "voice": {
                    "engine_id": "xtts",
                    "commercial_eligible": True,
                    "publish_blocked": False,
                    "owner_listening_approved": True,
                    "layers": {k: "OK" for k in ("code", "weights_or_service", "training_data", "reference_voice", "voice_identity", "output")},
                },
                "fonts": [{"name": "Cairo", "license": "OFL-1.1", "commercial_eligible": True}],
                "sfx": [{"name": "foley", "license": "CC0", "commercial_eligible": True, "kind": "non_music_foley"}],
                "visuals": [{"name": "shader", "license": "MIT", "commercial_eligible": True}],
                "script_sources": [{"title": "a"}, {"title": "b"}],
            }
            proc.stdin.write(encode_cl({
                "jsonrpc": "2.0", "id": 5, "method": "tools/call",
                "params": {"name": "check_rights_gate", "arguments": {"manifest": bad_manifest, "mode": "publish"}},
            }))
            proc.stdin.flush()
            r5 = read_cl(proc)
            self.assertFalse(r5["result"]["isError"])
            rg_data = json.loads(r5["result"]["content"][0]["text"])
            self.assertEqual(rg_data["verdict"], "BLOCKED")

            proc.stdin.write(encode_cl({
                "jsonrpc": "2.0", "id": 6, "method": "tools/call",
                "params": {"name": "simulate_recipes", "arguments": {"n_samples": 5000, "mode": "publish", "seed": 9}},
            }))
            proc.stdin.flush()
            r6 = read_cl(proc)
            self.assertFalse(r6["result"]["isError"])
            sim_data = json.loads(r6["result"]["content"][0]["text"])
            self.assertEqual(sim_data["audience_calibration"], "COLD_START_UNVERIFIED")
            self.assertEqual(sim_data["search_space"]["red_line_schema_hits"], 0)
            proc.stdin.close()
            proc.wait(timeout=5)
        finally:
            for stream in (proc.stdin, proc.stdout, proc.stderr):
                if stream is not None:
                    try:
                        stream.close()
                    except OSError:
                        pass
            if proc.poll() is None:
                proc.kill()
                proc.wait(timeout=5)

        # 2. Test newline-delimited JSON-RPC framing quickly.
        line_in = (
            json.dumps({"jsonrpc": "2.0", "id": 10, "method": "ping"}) + "\n"
            + json.dumps({"jsonrpc": "2.0", "id": 11, "method": "tools/call", "params": {"name": "get_factory_status", "arguments": {}}}) + "\n"
        )
        res = subprocess.run(
            [sys.executable, str(server)],
            input=line_in, text=True, capture_output=True, timeout=10, check=True,
        )
        lines = [json.loads(ln) for ln in res.stdout.strip().splitlines()]
        self.assertEqual(len(lines), 2)
        self.assertEqual(lines[0]["id"], 10)
        self.assertEqual(lines[1]["id"], 11)
        self.assertFalse(lines[1]["result"]["isError"])


if __name__ == "__main__":
    unittest.main()
