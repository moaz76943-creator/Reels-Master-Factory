#!/usr/bin/env python3
"""Zero-dependency local stdio MCP server for Reels-Master-Factory.

Supports BOTH standard MCP Content-Length header framing AND newline-delimited
JSON-RPC 2.0 lines so Antigravity, Claude/Cursor, and all 4 MUSE accounts can
automate optimization, validation, rights checks, creative critique, and ledger
recording identically — 100% locally on CPU with zero AI quota or network needed.

Exposed tools (7):
  1. simulate_recipes
  2. validate_reel_spec
  3. check_rights_gate
  4. run_creative_critic
  5. simulate_viewer_review
  6. record_experiment
  7. get_factory_status

Safety: stdout carries ONLY JSON-RPC frames; logs go to stderr.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.arabic import arabic_tts_lint, script_validator  # noqa: E402
from src.optimizer import recipe_simulator  # noqa: E402
from src.pipeline import style_registry  # noqa: E402
from src.quality import creative_critic, rights_gate, viewer_simulator  # noqa: E402

SERVER_INFO = {"name": "reels-master-factory", "version": "1.0.0"}
PROTOCOL_VERSION = "2024-11-05"

TOOLS: list[dict[str, Any]] = [
    {
        "name": "simulate_recipes",
        "description": (
            "Run Multi-Fidelity Bayesian Ridge + MAP-Elites + Pareto optimization across "
            "the zero-red-line combinatorial recipe space (supports N=1,000,000 in ~2s on CPU)."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "n_samples": {"type": "integer", "minimum": 100, "maximum": 5000000, "default": 100000},
                "mode": {"type": "string", "enum": ["publish", "prototype"], "default": "publish"},
                "budget_min": {"type": "number", "minimum": 1.0, "default": 12.0},
                "top_exploit": {"type": "integer", "minimum": 1, "maximum": 30, "default": 10},
                "top_explore": {"type": "integer", "minimum": 1, "maximum": 20, "default": 5},
                "seed": {"type": "integer", "default": 42},
                "strict_craft": {"type": "boolean", "default": True},
                "ledger_path": {"type": "string"},
                "archive_out": {"type": "string"},
            },
        },
    },
    {
        "name": "validate_reel_spec",
        "description": (
            "Validate a reel_spec.json (by path or inline object) against 3-text Arabic "
            "separation, TTS lint, 1:1 number mapping, owner red lines, and style diversity."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "spec_path": {"type": "string", "description": "Path to reel_spec.json"},
                "spec": {"type": "object", "description": "Inline reel_spec JSON object"},
                "dictionary_path": {"type": "string"},
                "min_diacritics": {"type": "number", "default": 0.25},
                "check_diversity": {"type": "boolean", "default": True},
            },
        },
    },
    {
        "name": "check_rights_gate",
        "description": (
            "Run the fail-closed 6-layer rights gate (publish or prototype mode) on a "
            "rights_manifest.json path or inline JSON object."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "manifest_path": {"type": "string"},
                "manifest": {"type": "object"},
                "mode": {"type": "string", "enum": ["publish", "prototype"], "default": "publish"},
            },
        },
    },
    {
        "name": "run_creative_critic",
        "description": (
            "Run deterministic directorial heuristics (opening hold, UI clutter, ghosting, "
            "phone focal contrast, first-1.5s hook, optional beat-sync) on an MP4 video."
        ),
        "inputSchema": {
            "type": "object",
            "required": ["video_path"],
            "properties": {
                "video_path": {"type": "string"},
                "timing_path": {"type": "string"},
                "compare_prev_path": {"type": "string"},
                "fps": {"type": "number", "default": 2.0},
            },
        },
    },
    {
        "name": "simulate_viewer_review",
        "description": (
            "Run harsh 4-persona mobile viewer simulation & perceptual anti-programmer-art "
            "audit (checks boring academic Arabic, dark empty void, blob geometry, repetition). "
            "Real audience virality always remains UNKNOWN."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "spec_path": {"type": "string"},
                "spec": {"type": "object"},
                "video_path": {"type": "string"},
                "stills_dir": {"type": "string"},
            },
        },
    },
    {
        "name": "record_experiment",
        "description": (
            "Append one real measured experiment or published audience retention row to "
            "registry/recipe_ledger.jsonl (never fabricates audience metrics)."
        ),
        "inputSchema": {
            "type": "object",
            "required": ["entry"],
            "properties": {
                "entry": {"type": "object"},
                "ledger_path": {"type": "string"},
            },
        },
    },
    {
        "name": "get_factory_status",
        "description": (
            "Return concise factory state: git branch/commit, style history count, "
            "recipe ledger counts, Head B calibration status, MAP-Elites archive summary, "
            "and standing publish blockers."
        ),
        "inputSchema": {"type": "object", "properties": {}},
    },
]


def _tool_simulate_recipes(args: dict[str, Any]) -> dict[str, Any]:
    ledger_path = args.get("ledger_path") or recipe_simulator.DEFAULT_LEDGER
    report = recipe_simulator.simulate_recipes(
        n_samples=int(args.get("n_samples", 100_000)),
        mode=str(args.get("mode", "publish")),
        budget_min=float(args.get("budget_min", 12.0)),
        top_exploit=int(args.get("top_exploit", 10)),
        top_explore=int(args.get("top_explore", 5)),
        seed=int(args.get("seed", 42)),
        strict_craft=bool(args.get("strict_craft", True)),
        ledger_path=ledger_path,
    )
    archive_out = args.get("archive_out")
    if archive_out:
        out_p = Path(archive_out)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        payload = {k: v for k, v in report.items() if k != "archive_champions"}
        out_p.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {k: v for k, v in report.items() if k != "archive_champions"}


def _tool_validate_reel_spec(args: dict[str, Any]) -> dict[str, Any]:
    if args.get("spec") is not None:
        spec = args["spec"]
    elif args.get("spec_path"):
        spec = json.loads(Path(args["spec_path"]).read_text(encoding="utf-8"))
    else:
        raise ValueError("provide either 'spec_path' or inline 'spec'")
    dict_words = (
        arabic_tts_lint.load_dictionary(args["dictionary_path"])
        if args.get("dictionary_path")
        else None
    )
    validation = script_validator.validate_spec(
        spec,
        min_diacritic_ratio=float(args.get("min_diacritics", 0.25)),
        dictionary_words=dict_words,
    )
    out: dict[str, Any] = {"script_validation": validation}
    if args.get("check_diversity", True):
        out["style_diversity"] = style_registry.check_similarity(spec)
    return out


def _tool_check_rights_gate(args: dict[str, Any]) -> dict[str, Any]:
    if args.get("manifest") is not None:
        manifest = args["manifest"]
    elif args.get("manifest_path"):
        manifest = json.loads(Path(args["manifest_path"]).read_text(encoding="utf-8"))
    else:
        raise ValueError("provide either 'manifest_path' or inline 'manifest'")
    return rights_gate.evaluate_manifest(manifest, mode=str(args.get("mode", "publish")))


def _tool_run_creative_critic(args: dict[str, Any]) -> dict[str, Any]:
    video_path = str(args["video_path"])
    fps = float(args.get("fps", 2.0))
    timing_beats = creative_critic._load_timing_beats(args.get("timing_path"))
    report = creative_critic.analyze_video(video_path, fps=fps, timing_beats=timing_beats)
    diff = None
    if args.get("compare_prev_path"):
        prev = creative_critic.analyze_video(str(args["compare_prev_path"]), fps=fps, timing_beats=timing_beats)
        diff = creative_critic.compare_reports(report, prev)
    return {"report": report, "comparison": diff} if diff else report


def _tool_simulate_viewer_review(args: dict[str, Any]) -> dict[str, Any]:
    spec = args.get("spec")
    if spec is None and args.get("spec_path"):
        spec = json.loads(Path(args["spec_path"]).read_text(encoding="utf-8"))
    stills = None
    if args.get("stills_dir"):
        sd = Path(args["stills_dir"])
        stills = sorted(p for p in sd.iterdir() if p.is_file() and p.suffix.lower() in (".png", ".jpg", ".jpeg"))
    return viewer_simulator.simulate_mobile_retention(
        spec=spec,
        video_path=args.get("video_path"),
        stills=stills,
    )


def _tool_record_experiment(args: dict[str, Any]) -> dict[str, Any]:
    ledger_path = args.get("ledger_path") or recipe_simulator.DEFAULT_LEDGER
    recorded = recipe_simulator.append_ledger_entry(ledger_path, args["entry"])
    return {"status": "RECORDED", "ledger": str(ledger_path), "entry": recorded}


def _git_info() -> dict[str, str]:
    try:
        br = subprocess.check_output(
            ["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=ROOT, text=True, stderr=subprocess.DEVNULL
        ).strip()
        sha = subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, text=True, stderr=subprocess.DEVNULL
        ).strip()
        return {"branch": br, "commit": sha}
    except (OSError, subprocess.CalledProcessError):
        return {"branch": "UNKNOWN", "commit": "UNKNOWN"}


def _tool_get_factory_status(_args: dict[str, Any]) -> dict[str, Any]:
    ledger_rows = recipe_simulator.load_ledger(recipe_simulator.DEFAULT_LEDGER)
    craft_rows = sum(1 for r in ledger_rows if r.get("craft_score") is not None)
    aud_rows = sum(1 for r in ledger_rows if r.get("audience_retention_pct") is not None)
    hist_path = ROOT / "registry" / "style_history.json"
    hist_entries = (
        json.loads(hist_path.read_text(encoding="utf-8")).get("entries", [])
        if hist_path.is_file()
        else []
    )
    arch_path = recipe_simulator.DEFAULT_ARCHIVE
    arch_summary = None
    if arch_path.is_file():
        arch = json.loads(arch_path.read_text(encoding="utf-8"))
        arch_summary = {
            "generated_at": arch.get("generated_at"),
            "map_elites": arch.get("map_elites"),
            "audience_calibration": arch.get("audience_calibration"),
        }
    return {
        "factory": "Reels-Master-Factory",
        "git": _git_info(),
        "style_history_entries": len(hist_entries),
        "ledger": {
            "total_rows": len(ledger_rows),
            "craft_rows": craft_rows,
            "real_audience_rows": aud_rows,
            "min_audience_for_calibration": recipe_simulator.MIN_AUDIENCE_ROWS_FOR_CALIBRATION,
            "audience_calibration": (
                "CALIBRATED_LIVE"
                if aud_rows >= recipe_simulator.MIN_AUDIENCE_ROWS_FOR_CALIBRATION
                else "COLD_START_UNVERIFIED"
            ),
        },
        "map_elites_archive": arch_summary,
        "standing_red_lines": [
            "branch feat/factory-v1-leidenfrost-pipeline only (no main merge)",
            "zero music/melody (non-musical Foley SFX only)",
            "male Arabic voice only (zero female voices)",
            "zero spending / paid APIs / public publishing without owner approval",
            "owner_listening_approved stays false until Saleem listens & approves",
        ],
    }


DISPATCH = {
    "simulate_recipes": _tool_simulate_recipes,
    "validate_reel_spec": _tool_validate_reel_spec,
    "check_rights_gate": _tool_check_rights_gate,
    "run_creative_critic": _tool_run_creative_critic,
    "simulate_viewer_review": _tool_simulate_viewer_review,
    "record_experiment": _tool_record_experiment,
    "get_factory_status": _tool_get_factory_status,
}


def handle_message(msg: dict[str, Any]) -> dict[str, Any] | None:
    msg_id = msg.get("id")
    method = msg.get("method", "")
    params = msg.get("params") or {}

    # Notifications (no id) require no response.
    if msg_id is None:
        return None

    try:
        if method == "initialize":
            result: dict[str, Any] = {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {"tools": {}},
                "serverInfo": SERVER_INFO,
            }
        elif method == "ping":
            result = {}
        elif method == "tools/list":
            result = {"tools": TOOLS}
        elif method == "tools/call":
            tname = params.get("name", "")
            targs = params.get("arguments") or {}
            fn = DISPATCH.get(tname)
            if fn is None:
                return {
                    "jsonrpc": "2.0",
                    "id": msg_id,
                    "error": {"code": -32601, "message": f"Unknown tool: {tname}"},
                }
            try:
                data = fn(targs)
                result = {
                    "content": [{"type": "text", "text": json.dumps(data, ensure_ascii=False, indent=2)}],
                    "isError": False,
                }
            except Exception as exc:  # noqa: BLE001 — return MCP tool error payload cleanly
                result = {
                    "content": [{"type": "text", "text": json.dumps({"error": str(exc)}, ensure_ascii=False)}],
                    "isError": True,
                }
        else:
            return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "error": {"code": -32601, "message": f"Method not found: {method}"},
            }
        return {"jsonrpc": "2.0", "id": msg_id, "result": result}
    except Exception as exc:  # noqa: BLE001
        return {
            "jsonrpc": "2.0",
            "id": msg_id,
            "error": {"code": -32603, "message": str(exc)},
        }


def _read_frame(stream: Any) -> tuple[dict[str, Any] | None, str | None]:
    """Read one JSON-RPC message; returns (msg, framing) where framing is 'cl' or 'line'."""
    while True:
        first = stream.readline()
        if not first:
            return None, None
        stripped = first.strip()
        if not stripped:
            continue
        if stripped.lower().startswith(b"content-length:"):
            length = int(stripped.split(b":", 1)[1].strip())
            # Consume remaining header lines until blank line.
            while True:
                hdr = stream.readline()
                if not hdr or hdr.strip() == b"":
                    break
            body = stream.read(length)
            if not body:
                return None, None
            return json.loads(body.decode("utf-8")), "cl"
        return json.loads(stripped.decode("utf-8")), "line"


def _write_frame(stream: Any, payload: dict[str, Any], framing: str) -> None:
    raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    if framing == "cl":
        header = f"Content-Length: {len(raw)}\r\n\r\n".encode("ascii")
        stream.write(header + raw)
    else:
        stream.write(raw + b"\n")
    stream.flush()


def serve_stdio() -> int:
    stdin = sys.stdin.buffer
    stdout = sys.stdout.buffer
    while True:
        try:
            msg, framing = _read_frame(stdin)
        except (ValueError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            print(f"[mcp-parse-error] {exc}", file=sys.stderr, flush=True)
            continue
        if msg is None or framing is None:
            break
        resp = handle_message(msg)
        if resp is not None:
            _write_frame(stdout, resp, framing)
    return 0


if __name__ == "__main__":
    sys.exit(serve_stdio())
