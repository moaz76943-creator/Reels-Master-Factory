---
name: reels-factory-produce
description: Produce a single vertical 1080x1920 30fps science/culture Reel end-to-end on CPU using the 5-tier multi-fidelity funnel (Spec/Rights/Style -> Stills-First -> 2-Worker WebGL2 Render -> QA/Critic).
---

# Reels Factory Produce

Use this skill when building a new Reel or upgraded revision while obeying every owner red line and minimizing wasted CPU render time.

## 5-Tier Multi-Fidelity Funnel
1. **Tier 0 — Recipe Pick:** Select a diverse, Pareto-strong niche from `registry/map_elites_archive.json` (use `reels-factory-optimize`).
2. **Tier 1 — Spec, Arabic, Rights & Diversity Gate (~3s):**
   - Validate via MCP `validate_reel_spec` and `check_rights_gate` (or CLI `src/arabic/script_validator.py`, `src/quality/rights_gate.py`, `src/pipeline/style_registry.py`).
   - Confirm: 3-text Arabic separation, `>= 2` verified sources, `>= 3` hooks compared, zero red lines (no music, no female voices, no people/faces/animals/sharp tools/alcohol/smoking/religious/astronomy/evolution).
3. **Tier 2 — Stills-First Visual Inspection (~8s):**
   - Render key timestamps BEFORE any full video render:
     ```bash
     python3 src/visual/engines/webgl_3d.py --variant full_v2 --scale 0.50 \
       --timing <timing_plan.json> --cues <cues_karaoke.json> \
       --stills 0.0,1.8,10.0,22.0,36.4 -o /tmp/reels_build/stills --json
     ```
   - Inspect every still visually for framing, headline headroom, reflections, clipping, and loop continuity.
4. **Tier 3 — Full 2-Worker Parallel Build:**
   - Build via `src/pipeline/build_reel.py` (`workers=2` WebGL2 CPU default, `CairoLocal` native `1080x1920`, Pillow+`libraqm` Arabic RTL karaoke, non-musical Foley SFX only).
   - Never commit `.mp4`, `.wav`, model weights, or secrets to git.
5. **Tier 4 — Mandatory Verification & Ledger Update:**
   - Run `qa_gate` (`6/6 PASS` technical) and MCP `run_creative_critic` with `--timing` (target `0` flags; never weaken thresholds).
   - Append real measured metrics to `registry/recipe_ledger.jsonl` via `record_experiment`. Keep `owner_listening_approved=false` until Saleem listens himself.
