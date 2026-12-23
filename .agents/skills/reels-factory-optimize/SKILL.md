---
name: reels-factory-optimize
description: Optimize and select diverse, non-repetitive, commercially eligible Reels production recipes using the local Multi-Fidelity Bayesian Ridge + MAP-Elites + Pareto simulator and real ledger calibration.
---

# Reels Factory Optimize

Use this skill before planning a new Reel (e.g., `R0002`, `R0003`) to avoid template collapse, wasted CPU renders, and Goodhart/cold-start illusions.

## Workflow
1. Check current factory state (via MCP `get_factory_status` or reading `registry/recipe_ledger.jsonl` and `registry/style_history.json`).
2. Run the 1,000,000-recipe local simulation (via MCP `simulate_recipes` or CLI):
   ```bash
   python3 src/optimizer/recipe_simulator.py simulate \
     --n 1000000 --mode publish --budget-min 12 --seed 42 \
     --archive-out registry/map_elites_archive.json \
     --out-json /tmp/reels_build/sim_1m_report.json \
     --out-md /tmp/reels_build/sim_1m_report.md
   ```
3. Inspect BOTH lists separately:
   - **Top Diverse Exploit Champions:** guaranteed unique `(primary_style x hook_type)` niches with anti-repetition novelty bonus against recent history.
   - **Top High-Uncertainty Explore Probes:** untested niches with highest Bayesian epistemic uncertainty (`craft_sigma`) for controlled learning.
4. **Honesty Check:** Always check `audience_calibration`. While `COLD_START_UNVERIFIED` (`< 10` real published rows), NEVER present `craft_ucb` as predicted views or virality.
5. After running a real build or receiving 48h/7d published metrics, append the real measurement via MCP `record_experiment` or:
   ```bash
   python3 src/optimizer/recipe_simulator.py record --entry-json '<json>'
   ```
   Leave `audience_retention_pct: null` (`"UNKNOWN"`) until real publishing provides data.
