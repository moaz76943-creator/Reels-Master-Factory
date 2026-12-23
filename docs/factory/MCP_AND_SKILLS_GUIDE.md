# Local MCP Server & Reusable Skills Guide (`MCP_AND_SKILLS_GUIDE`)

Zero-cost, zero-dependency, CPU-only automation contracts shared by Antigravity and all 4 MUSE accounts (`MUSE-01`..`MUSE-04`). Runs 100% locally with zero ongoing AI quota dependency.

## 1. Local Stdio MCP Server (`src/mcp/factory_mcp_server.py`)

Supports **both** standard MCP `Content-Length` framing and newline-delimited JSON-RPC 2.0 lines over `stdio`.

### `mcpServers` JSON Configuration
```json
{
  "mcpServers": {
    "reels-master-factory": {
      "command": "python3",
      "args": ["/path/to/Reels-Master-Factory/src/mcp/factory_mcp_server.py"],
      "env": {
        "PYTHONUNBUFFERED": "1"
      }
    }
  }
}
```

### Exposed Tools (7)
| Tool | Purpose | Key Parameters |
|---|---|---|
| `simulate_recipes` | Run 1M-scale Multi-Fidelity Bayesian Ridge + MAP-Elites + Pareto optimization | `n_samples`, `mode` (`publish`/`prototype`), `budget_min`, `top_exploit`, `top_explore`, `seed`, `archive_out` |
| `validate_reel_spec` | 3-text Arabic separation, TTS lint, 1:1 numbers, red lines, style diversity | `spec_path` or `spec`, `dictionary_path`, `min_diacritics`, `check_diversity` |
| `check_rights_gate` | Fail-closed 6-layer rights gate | `manifest_path` or `manifest`, `mode` (`publish`/`prototype`) |
| `run_creative_critic` | Opening hold, UI clutter, ghost spikes, phone contrast, beat-sync & A/B diff | `video_path`, `timing_path`, `compare_prev_path`, `fps` |
| `simulate_viewer_review` | Harsh 4-persona mobile viewer & perceptual anti-void/blob/boredom critic | `spec_path` or `spec`, `video_path`, `stills_dir` |
| `record_experiment` | Append real measured run / real audience retention row to `registry/recipe_ledger.jsonl` | `entry`, `ledger_path` |
| `get_factory_status` | Branch/commit, ledger counts, Head B calibration status, archive summary, red lines | `{}` |

### Direct CLI Equivalents (Without Any MCP Client)
```bash
# 1. Scaffold a new Reel from ready-to-use templates (T01..T04)
python3 scripts/init_reel_from_template.py --template T01_3d_cutaway_machine --reel-id R0002_topic --title "عنوان الفيديو"

# 2. Run harsh 4-persona viewer simulation BEFORE rendering
python3 src/quality/viewer_simulator.py --spec reels/R0002_topic/reel_spec.json

# 3. Run 1,000,000-recipe Bayesian + MAP-Elites + Pareto simulation
python3 src/optimizer/recipe_simulator.py simulate \
  --n 1000000 --mode publish --budget-min 12 --seed 42 \
  --archive-out registry/map_elites_archive.json \
  --out-json /tmp/reels_build/sim_1m_report.json \
  --out-md /tmp/reels_build/sim_1m_report.md

# 4. Record a real measured experiment or 48h/7d published video
python3 src/optimizer/recipe_simulator.py record \
  --entry-json '{"run_id":"R0002_v1","experiment":"EXP-012","recipe":{"primary_style":"mechanical_cutaway","visual_engine":"threejs_studio","hook_type":"before_after_cutaway"},"cpu_render_min":10.5,"craft_score":86.0,"audience_retention_pct":null}'

# 5. Validate script, rights, diversity, and creative critic
python3 src/arabic/script_validator.py templates/reels/T01_3d_cutaway_machine/reel_spec.json
python3 src/pipeline/style_registry.py templates/reels/T01_3d_cutaway_machine/reel_spec.json
python3 src/quality/creative_critic.py /path/to/video.mp4 --timing /path/to/timing_plan.json
```

## 2. Reusable Factory Skills (`.agents/skills/`)

- **`reels-factory-optimize`** (`.agents/skills/reels-factory-optimize/SKILL.md`): run 1M simulation, inspect distinct exploit champions vs high-uncertainty explore probes, honor `COLD_START_UNVERIFIED`, record real outcomes.
- **`reels-factory-produce`** (`.agents/skills/reels-factory-produce/SKILL.md`): execute the 5-tier multi-fidelity production funnel (`Spec/Rights/Style -> Stills-First -> 2-Worker WebGL2 -> QA/Critic -> Ledger`).
- **`reels-factory-audit`** (`.agents/skills/reels-factory-audit/SKILL.md`): harsh flaws-first visual/mobile audit, 6-layer rights audit, regression tests, secret scan, branch safety.

## 3. How Each MUSE Account Uses This Independently
- **`MUSE-01` (Engineering/Automation):** wires `factory_mcp_server.py` into automation, runs `tests/test_optimizer_and_mcp.py`, maintains `recipe_space.json` cost curves as engines improve.
- **`MUSE-02` (Animation/Direction):** pulls underused `(primary_style x hook_type)` niches from `registry/map_elites_archive.json` so consecutive reels never clone `R0001`, then executes `reels-factory-produce`.
- **`MUSE-03` (Arabic Audio/Sync):** tests commercial male voice backends (`human_wav`, `audar_gguf_local`, `voxcpm2_local`, `silma_local`), updates `voice_cpu_min` and records measured audio/sync runs via `record_experiment`.
- **`MUSE-04` (Hooks/Retention):** uses `top_explore_probes` to design controlled hook experiments, validates scripts via `validate_reel_spec`, and feeds real 48h/7d retention rows into `record_experiment` so **Head B** unlocks automatically at `>= 10` real published rows.
