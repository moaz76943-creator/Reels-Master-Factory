---
name: reels-factory-audit
description: Perform harsh, evidence-first technical, creative, rights, diversity, and security auditing on Reels-Master-Factory outputs before handover or commit.
---

# Reels Factory Audit

Assume a mobile viewer will swipe away in any second. Technical PASS never proves creative mastery or virality.

## Mandatory Audit Checklist
1. **Harsh Visual & Creative Critic (Flaws First):**
   - Run MCP `run_creative_critic` (or `python3 src/quality/creative_critic.py <video.mp4> --timing <timing_plan.json> --compare-prev <prev.mp4>`).
   - Inspect both the full contact sheet and the `270px` mobile shrink sheet visually.
   - Verify `opening_hold_s <= 4.5s`, `max_composition_hold_s <= 6.5s`, `ui_clutter_score <= 0.08`, `beat_sync` aligned, and `0` transition ghost spikes.
2. **6-Layer Fail-Closed Rights Audit:**
   - Run MCP `check_rights_gate` in BOTH `prototype` and `publish` modes.
   - Hard-banned voices (`piper`, `tiny_voca`, `supertonic`, `taim`, `xtts`, `fasih_cpml`, `habibi_nc`) and `PolyForm NC` runtimes (`ttf-home`) are forbidden in ALL modes.
   - Female voices (`Nabra-82M`) violate owner red line.
   - Never flip `owner_listening_approved` to `true` automatically.
3. **Regression & Secret Hygiene:**
   - Run `python3 -m unittest discover -s tests -v` (all tests must pass).
   - Run `python3 scripts/secret_scan.py .` (must print `CLEAN: 0 finding(s)`).
   - Verify `git status -s` shows zero `.mp4`, `.wav`, model weights, or credential files, and confirm `main` branch is untouched.
4. **Honest Calibration Check:**
   - Confirm `audience_metrics` remains `UNKNOWN` / `COLD_START_UNVERIFIED` until real published retention data (`>= 10` rows) is recorded in `registry/recipe_ledger.jsonl`.
