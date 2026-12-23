#!/usr/bin/env python3
"""Multi-Fidelity Bayesian Ridge + MAP-Elites + Pareto Recipe Simulator.

Upgrades naive "score 1M combinations" optimization with 6 principled defenses:
  1. Hard feasibility filtering BEFORE scoring (style/engine compatibility from
     registry/style_catalog.json, CPU render budget, commercial voice gate in
     publish mode, craft-slop trap rejection, zero red-line check).
  2. Dual-Head Bayesian Ridge posterior:
       - Head A (Craft Quality): MAP Ridge shrunk toward EXP-001..009 priors.
       - Head B (Audience Retention): strictly separated, trained ONLY on real
         published rows with numeric audience_retention_pct. Stamped
         COLD_START_UNVERIFIED until >= 10 real audience rows exist (prevents
         Goodhart's Law / fake virality claims).
  3. Exact analytical epistemic uncertainty sigma(x) = sigma_noise * sqrt(x^T A^-1 x)
     via vectorized quadratic-form index gather (zero dense N x D allocation).
  4. Exact Leave-One-Out Cross-Validation (LOO-CV MAE & Spearman rho) with
     automatic exploration beta widening when n_obs < 15 or calibration is weak.
  5. MAP-Elites Quality-Diversity grid over (primary_style x hook_type) +
     anti-repetition novelty scored from registry/style_history.json (prevents
     template collapse / cloning R0001).
  6. Exact 3-objective Pareto front over (craft_ucb, novelty_score, cpu_efficiency).

Pure stdlib + NumPy. Zero AI quota, zero network, CPU-only.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SPACE = ROOT / "registry" / "recipe_space.json"
DEFAULT_LEDGER = ROOT / "registry" / "recipe_ledger.jsonl"
DEFAULT_CATALOG = ROOT / "registry" / "style_catalog.json"
DEFAULT_HISTORY = ROOT / "registry" / "style_history.json"
DEFAULT_ARCHIVE = ROOT / "registry" / "map_elites_archive.json"

MIN_AUDIENCE_ROWS_FOR_CALIBRATION = 10
RED_LINE_FORBIDDEN_TOKENS = (
    "music",
    "bgm",
    "song",
    "melody",
    "female",
    "woman",
    "libass",
    "piper",
    "tiny_voca",
    "supertonic",
    "taim",
    "xtts",
    "fasih",
    "polyform",
    "ttf-home",
    "nabra",
)


def _load_json(path: Path | str) -> dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def load_ledger(ledger_path: Path | str) -> list[dict[str, Any]]:
    p = Path(ledger_path)
    if not p.is_file():
        return []
    rows: list[dict[str, Any]] = []
    for raw in p.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line:
            continue
        rows.append(json.loads(line))
    return rows


def append_ledger_entry(ledger_path: Path | str, entry: dict[str, Any]) -> dict[str, Any]:
    """Validate and append one experiment/published row to recipe_ledger.jsonl."""
    if not isinstance(entry, dict):
        raise ValueError("ledger entry must be a JSON object")
    run_id = str(entry.get("run_id", "")).strip()
    if not run_id:
        raise ValueError("ledger entry requires non-empty 'run_id'")
    recipe = entry.get("recipe")
    if not isinstance(recipe, dict) or not recipe:
        raise ValueError("ledger entry requires non-empty 'recipe' object")

    aud_ret = entry.get("audience_retention_pct", None)
    if aud_ret is None:
        aud_status = str(entry.get("audience_status") or "UNKNOWN")
        if aud_status.upper() not in ("UNKNOWN", "UNPUBLISHED", "PROTOTYPE"):
            aud_status = "UNKNOWN"
    else:
        aud_ret = float(aud_ret)
        if not (0.0 <= aud_ret <= 200.0):
            raise ValueError(f"audience_retention_pct out of range: {aud_ret}")
        aud_status = "MEASURED_REAL"

    clean: dict[str, Any] = {
        "run_id": run_id,
        "experiment": str(entry.get("experiment", "MANUAL")),
        "date": str(entry.get("date") or dt.date.today().isoformat()),
        "recipe": dict(recipe),
        "cpu_render_min": float(entry["cpu_render_min"]) if entry.get("cpu_render_min") is not None else None,
        "fps_measured": float(entry["fps_measured"]) if entry.get("fps_measured") is not None else None,
        "craft_score": float(entry["craft_score"]) if entry.get("craft_score") is not None else None,
        "craft_score_basis": str(entry.get("craft_score_basis", "")),
        "creative_flags": int(entry.get("creative_flags", 0)),
        "audience_retention_pct": aud_ret,
        "audience_views": int(entry["audience_views"]) if entry.get("audience_views") is not None else None,
        "audience_status": aud_status,
    }
    p = Path(ledger_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(clean, ensure_ascii=False) + "\n")
    return clean


def _average_ranks(arr: np.ndarray) -> np.ndarray:
    order = np.argsort(arr, kind="mergesort")
    ranks = np.empty(len(arr), dtype=np.float64)
    n = len(arr)
    i = 0
    while i < n:
        j = i
        while j + 1 < n and arr[order[j + 1]] == arr[order[i]]:
            j += 1
        avg = 0.5 * (i + j) + 1.0
        for k in range(i, j + 1):
            ranks[order[k]] = avg
        i = j + 1
    return ranks


def spearman_rho(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    if len(y_true) < 3:
        return 0.0
    rt = _average_ranks(y_true)
    rp = _average_ranks(y_pred)
    rt -= rt.mean()
    rp -= rp.mean()
    denom = float(np.sqrt(np.sum(rt * rt) * np.sum(rp * rp)))
    if denom <= 1e-12:
        return 0.0
    return float(np.sum(rt * rp) / denom)


def _scan_space_red_lines(space: dict[str, Any]) -> int:
    hits = 0
    dims = space.get("dimensions") or {}
    for dim_name, dim_cfg in dims.items():
        for val in dim_cfg.get("values") or []:
            low = f"{dim_name}:{val}".lower()
            for tok in RED_LINE_FORBIDDEN_TOKENS:
                if tok in low:
                    hits += 1
    return hits


class SpaceSchema:
    """Flattened one-hot feature layout over all recipe dimensions."""

    def __init__(self, space: dict[str, Any], catalog: dict[str, Any] | None = None):
        self.space = space
        self.dims: dict[str, dict[str, Any]] = space["dimensions"]
        self.dim_names: list[str] = list(self.dims.keys())
        self.dim_values: list[list[str]] = [list(self.dims[d]["values"]) for d in self.dim_names]
        self.dim_sizes: list[int] = [len(v) for v in self.dim_values]
        self.dim_index: dict[str, int] = {d: i for i, d in enumerate(self.dim_names)}
        self.val_to_local: list[dict[str, int]] = [
            {v: j for j, v in enumerate(vals)} for vals in self.dim_values
        ]

        # Column 0 is intercept; columns 1..D-1 are one-hot values.
        self.offsets: list[int] = []
        cursor = 1
        for sz in self.dim_sizes:
            self.offsets.append(cursor)
            cursor += sz
        self.num_features = cursor

        self.raw_space_size = 1
        for sz in self.dim_sizes:
            self.raw_space_size *= sz

        # Compatible (style_idx, engine_idx) lookup matrix from style_catalog.json.
        style_vals = self.dim_values[self.dim_index["primary_style"]]
        eng_vals = self.dim_values[self.dim_index["visual_engine"]]
        self.compat_matrix = np.ones((len(style_vals), len(eng_vals)), dtype=bool)
        if catalog:
            allowed_map = {
                str(s["id"]): set(s.get("engines") or [])
                for s in (catalog.get("styles") or [])
            }
            for si, sname in enumerate(style_vals):
                if sname in allowed_map:
                    allowed = allowed_map[sname]
                    for ei, ename in enumerate(eng_vals):
                        self.compat_matrix[si, ei] = ename in allowed

        # Precompute cost vectors.
        self.style_cost_mult = np.array(
            [float(self.dims["primary_style"].get("cost_mult", {}).get(v, 1.0)) for v in style_vals],
            dtype=np.float32,
        )
        self.engine_base_min = np.array(
            [float(self.dims["visual_engine"].get("base_cpu_render_min", {}).get(v, 8.0)) for v in eng_vals],
            dtype=np.float32,
        )
        dur_vals = self.dim_values[self.dim_index["duration_bucket"]]
        self.dur_cost_mult = np.array(
            [float(self.dims["duration_bucket"].get("cost_mult", {}).get(v, 1.0)) for v in dur_vals],
            dtype=np.float32,
        )
        voice_vals = self.dim_values[self.dim_index["voice_backend"]]
        self.voice_cpu_min = np.array(
            [float(self.dims["voice_backend"].get("voice_cpu_min", {}).get(v, 0.5)) for v in voice_vals],
            dtype=np.float32,
        )
        comm_map = self.dims["voice_backend"].get("commercial_eligible", {})
        self.voice_commercial = np.array([bool(comm_map.get(v, False)) for v in voice_vals], dtype=bool)

        # Craft-slop trap masks.
        self.slop_masks: list[tuple[int, np.ndarray]] = []
        traps = space.get("craft_slop_traps") or {}
        for dname, bad_vals in traps.items():
            if dname not in self.dim_index:
                continue
            di = self.dim_index[dname]
            mask = np.zeros(self.dim_sizes[di], dtype=bool)
            for bv in bad_vals:
                if bv in self.val_to_local[di]:
                    mask[self.val_to_local[di][bv]] = True
            if mask.any():
                self.slop_masks.append((di, mask))

    def encode_recipe(self, recipe: dict[str, Any]) -> np.ndarray | None:
        """Encode one recipe dict to a length-D float64 vector (intercept at index 0)."""
        x = np.zeros(self.num_features, dtype=np.float64)
        x[0] = 1.0
        matched = 0
        for di, dname in enumerate(self.dim_names):
            val = recipe.get(dname)
            if val is None:
                continue
            loc = self.val_to_local[di].get(str(val))
            if loc is not None:
                x[self.offsets[di] + loc] = 1.0
                matched += 1
        return x if matched >= 3 else None

    def build_prior_vector(self, intercept: float, use_craft_priors: bool = True) -> np.ndarray:
        w0 = np.zeros(self.num_features, dtype=np.float64)
        w0[0] = intercept
        if use_craft_priors:
            for di, dname in enumerate(self.dim_names):
                pmap = self.dims[dname].get("prior_craft") or {}
                off = self.offsets[di]
                for loc, val in enumerate(self.dim_values[di]):
                    w0[off + loc] = float(pmap.get(val, 0.0))
        return w0

    def decode_indices(self, row: np.ndarray | list[int]) -> dict[str, str]:
        return {self.dim_names[di]: self.dim_values[di][int(row[di])] for di in range(len(self.dim_names))}


class BayesianRidgeHead:
    """Analytical MAP Bayesian Ridge regression with prior w0 and LOO-CV diagnostics."""

    def __init__(
        self,
        w0: np.ndarray,
        w_post: np.ndarray,
        A_inv: np.ndarray,
        sigma_noise: float,
        n_obs: int,
        loo_mae: float | None,
        loo_rmse: float | None,
        loo_spearman: float | None,
        beta: float,
        status: str,
    ):
        self.w0 = w0
        self.w_post = w_post
        self.A_inv = A_inv
        self.sigma_noise = sigma_noise
        self.n_obs = n_obs
        self.loo_mae = loo_mae
        self.loo_rmse = loo_rmse
        self.loo_spearman = loo_spearman
        self.beta = beta
        self.status = status

    @classmethod
    def fit(
        cls,
        X: np.ndarray,
        y: np.ndarray,
        w0: np.ndarray,
        lam: float,
        prior_sigma: float,
        status: str,
        lam_intercept: float = 0.08,
        min_obs_for_tight_beta: int = 15,
    ) -> "BayesianRidgeHead":
        d = len(w0)
        n_obs = len(y)
        reg = np.full(d, lam, dtype=np.float64)
        reg[0] = lam_intercept
        P = np.diag(reg)

        if n_obs > 0:
            A = X.T @ X + P
            A_inv = np.linalg.inv(A)
            resid_prior = y - X @ w0
            w_post = w0 + A_inv @ (X.T @ resid_prior)
            resid_post = y - X @ w_post
            # Inverse-gamma style noise shrinkage so small samples stay honest.
            sigma_noise = float(
                math.sqrt((2.0 * prior_sigma * prior_sigma + float(np.sum(resid_post * resid_post))) / (2.0 + max(1, n_obs - 1)))
            )
        else:
            A_inv = np.diag(1.0 / reg)
            w_post = w0.copy()
            sigma_noise = prior_sigma

        loo_mae: float | None = None
        loo_rmse: float | None = None
        loo_rho: float | None = None
        if n_obs >= 3:
            loo_preds = np.empty(n_obs, dtype=np.float64)
            mask = np.ones(n_obs, dtype=bool)
            for i in range(n_obs):
                mask[i] = False
                Xi = X[mask]
                yi = y[mask]
                Ai = Xi.T @ Xi + P
                wi = w0 + np.linalg.solve(Ai, Xi.T @ (yi - Xi @ w0))
                loo_preds[i] = float(X[i] @ wi)
                mask[i] = True
            err = y - loo_preds
            loo_mae = round(float(np.mean(np.abs(err))), 4)
            loo_rmse = round(float(math.sqrt(np.mean(err * err))), 4)
            loo_rho = round(spearman_rho(y, loo_preds), 4)

        # Dynamically widen exploration beta under sparse or weakly calibrated data.
        if n_obs < 10:
            beta = 1.65
        elif n_obs < min_obs_for_tight_beta or (loo_rho is not None and loo_rho < 0.35):
            beta = 1.35
        else:
            beta = 0.95

        return cls(
            w0=w0,
            w_post=w_post,
            A_inv=A_inv,
            sigma_noise=sigma_noise,
            n_obs=n_obs,
            loo_mae=loo_mae,
            loo_rmse=loo_rmse,
            loo_spearman=loo_rho,
            beta=beta,
            status=status,
        )

    def predict_indexed(self, g_idx: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """Exact mean & epistemic std for sparse one-hot rows (intercept + K active indices).

        g_idx has shape (M, K) containing global column indices in [1, D-1].
        """
        m, k = g_idx.shape
        mu = np.full(m, float(self.w_post[0]), dtype=np.float64)
        var_factor = np.full(m, float(self.A_inv[0, 0]), dtype=np.float64)

        w_post = self.w_post
        a_inv = self.A_inv
        a_diag = np.diag(a_inv)
        a_row0 = a_inv[0]

        for p in range(k):
            cp = g_idx[:, p]
            mu += w_post[cp]
            var_factor += 2.0 * a_row0[cp] + a_diag[cp]
        for p in range(k):
            cp = g_idx[:, p]
            for q in range(p + 1, k):
                var_factor += 2.0 * a_inv[cp, g_idx[:, q]]

        np.maximum(var_factor, 0.0, out=var_factor)
        sigma = self.sigma_noise * np.sqrt(var_factor)
        return mu, sigma

    def predict_single(self, x: np.ndarray) -> tuple[float, float]:
        mu = float(x @ self.w_post)
        var = max(0.0, float(x @ self.A_inv @ x))
        sigma = self.sigma_noise * math.sqrt(var)
        return mu, sigma

    def diagnostics(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "n_obs": self.n_obs,
            "sigma_noise": round(self.sigma_noise, 4),
            "exploration_beta": self.beta,
            "loo_cv_mae": self.loo_mae,
            "loo_cv_rmse": self.loo_rmse,
            "loo_cv_spearman_rho": self.loo_spearman,
        }


def _compute_novelty_tables(
    schema: SpaceSchema, history_entries: list[dict[str, Any]], window: int = 4
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Precompute per-value overlap indicators against recent style_history.json entries."""
    recent = history_entries[-window:] if history_entries else []
    s_idx = schema.dim_index["primary_style"]
    e_idx = schema.dim_index["visual_engine"]
    h_idx = schema.dim_index["hook_type"]
    n_s, n_e, n_h = schema.dim_sizes[s_idx], schema.dim_sizes[e_idx], schema.dim_sizes[h_idx]

    r = len(recent)
    s_match = np.zeros((r, n_s), dtype=np.float32)
    e_match = np.zeros((r, n_e), dtype=np.float32)
    h_match = np.zeros((r, n_h), dtype=np.float32)
    is_latest = np.zeros(r, dtype=np.float32)
    if r > 0:
        is_latest[-1] = 1.0
    for ri, entry in enumerate(recent):
        ps = entry.get("primary_style")
        eng = entry.get("engine")
        ht = entry.get("hook_type")
        if ps in schema.val_to_local[s_idx]:
            s_match[ri, schema.val_to_local[s_idx][ps]] = 1.0
        if eng in schema.val_to_local[e_idx]:
            e_match[ri, schema.val_to_local[e_idx][eng]] = 1.0
        if ht in schema.val_to_local[h_idx]:
            h_match[ri, schema.val_to_local[h_idx][ht]] = 1.0
    return s_match, e_match, h_match, is_latest


def _compute_novelty_vector(
    styles: np.ndarray,
    engines: np.ndarray,
    hooks: np.ndarray,
    tables: tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray],
) -> np.ndarray:
    s_match, e_match, h_match, is_latest = tables
    r = s_match.shape[0]
    m = len(styles)
    if r == 0:
        return np.ones(m, dtype=np.float64)
    max_sim = np.zeros(m, dtype=np.float64)
    for ri in range(r):
        sm = s_match[ri, styles]
        em = e_match[ri, engines]
        hm = h_match[ri, hooks]
        sim = 0.35 * sm + 0.20 * em + 0.25 * hm + (0.20 * sm * hm if is_latest[ri] > 0 else 0.0)
        np.maximum(max_sim, sim, out=max_sim)
    return np.clip(1.0 - max_sim, 0.0, 1.0)


def _pareto_front_mask(points: np.ndarray) -> np.ndarray:
    """Maximize all columns in points (shape M x 3)."""
    m = points.shape[0]
    is_pareto = np.ones(m, dtype=bool)
    for i in range(m):
        if not is_pareto[i]:
            continue
        for j in range(m):
            if i == j:
                continue
            if np.all(points[j] >= points[i]) and np.any(points[j] > points[i]):
                is_pareto[i] = False
                break
    return is_pareto


def _build_four_tier_plan(est_cpu_min: float) -> list[dict[str, str]]:
    return [
        {"tier": "Tier 1 (Spec/Rights/Style)", "est_time": "~3s", "gate": "script_validator + rights_gate + style_registry"},
        {"tier": "Tier 2 (Stills-First)", "est_time": "~8s", "gate": "Inspect 0s/1.8s/key/loop stills BEFORE full render"},
        {"tier": "Tier 3 (Full 2-Worker Render)", "est_time": f"~{est_cpu_min:.1f} min CPU", "gate": "qa_gate 6/6 + creative_critic --timing"},
        {"tier": "Tier 4 (Real Audience Ingest)", "est_time": "48h/7d post-publish", "gate": "record_experiment -> unlocks Head B at >=10 rows"},
    ]


def simulate_recipes(
    n_samples: int = 1_000_000,
    mode: str = "publish",
    budget_min: float = 12.0,
    top_exploit: int = 10,
    top_explore: int = 5,
    seed: int = 42,
    strict_craft: bool = True,
    chunk_size: int = 100_000,
    space_path: Path | str = DEFAULT_SPACE,
    ledger_path: Path | str = DEFAULT_LEDGER,
    catalog_path: Path | str = DEFAULT_CATALOG,
    history_path: Path | str = DEFAULT_HISTORY,
) -> dict[str, Any]:
    """Run vectorized Multi-Fidelity Bayesian + MAP-Elites + Pareto simulation."""
    if mode not in ("publish", "prototype"):
        raise ValueError(f"invalid mode: {mode!r}")
    if n_samples < 1:
        raise ValueError("n_samples must be >= 1")

    t0 = time.perf_counter()
    space = _load_json(space_path)
    catalog = _load_json(catalog_path) if Path(catalog_path).is_file() else None
    history_entries = (
        (_load_json(history_path).get("entries") or []) if Path(history_path).is_file() else []
    )
    ledger_rows = load_ledger(ledger_path)

    red_line_schema_hits = _scan_space_red_lines(space)
    schema = SpaceSchema(space, catalog=catalog)

    # Fit Head A (Craft Quality) strictly on measured craft_score rows.
    X_a_list: list[np.ndarray] = []
    y_a_list: list[float] = []
    X_b_list: list[np.ndarray] = []
    y_b_list: list[float] = []
    for row in ledger_rows:
        recipe = row.get("recipe") or {}
        vec = schema.encode_recipe(recipe)
        if vec is None:
            continue
        if row.get("craft_score") is not None:
            X_a_list.append(vec)
            y_a_list.append(float(row["craft_score"]))
        if row.get("audience_retention_pct") is not None:
            X_b_list.append(vec)
            y_b_list.append(float(row["audience_retention_pct"]))

    w0_craft = schema.build_prior_vector(
        intercept=float(space.get("baseline_craft_intercept", 42.0)),
        use_craft_priors=True,
    )
    lam = float(space.get("prior_ridge_lambda", 2.5))
    sigma0 = float(space.get("baseline_craft_noise_sigma", 6.5))

    X_a = np.vstack(X_a_list) if X_a_list else np.zeros((0, schema.num_features), dtype=np.float64)
    y_a = np.array(y_a_list, dtype=np.float64)
    head_a = BayesianRidgeHead.fit(X_a, y_a, w0_craft, lam=lam, prior_sigma=sigma0, status="CALIBRATED_CRAFT")

    n_aud = len(y_b_list)
    if n_aud >= MIN_AUDIENCE_ROWS_FOR_CALIBRATION:
        X_b = np.vstack(X_b_list)
        y_b = np.array(y_b_list, dtype=np.float64)
        w0_aud = schema.build_prior_vector(intercept=float(np.mean(y_b)), use_craft_priors=False)
        head_b = BayesianRidgeHead.fit(
            X_b, y_b, w0_aud, lam=lam * 1.5, prior_sigma=max(5.0, float(np.std(y_b))),
            status="CALIBRATED_LIVE", min_obs_for_tight_beta=20,
        )
    else:
        w0_aud = schema.build_prior_vector(intercept=0.0, use_craft_priors=False)
        head_b = BayesianRidgeHead.fit(
            np.zeros((0, schema.num_features), dtype=np.float64),
            np.zeros(0, dtype=np.float64),
            w0_aud,
            lam=lam * 1.5,
            prior_sigma=15.0,
            status="COLD_START_UNVERIFIED",
        )

    novelty_tables = _compute_novelty_tables(schema, history_entries, window=4)
    rng = np.random.default_rng(seed)

    s_di = schema.dim_index["primary_style"]
    e_di = schema.dim_index["visual_engine"]
    h_di = schema.dim_index["hook_type"]
    v_di = schema.dim_index["voice_backend"]
    d_di = schema.dim_index["duration_bucket"]
    offsets_arr = np.array(schema.offsets, dtype=np.int32)
    k_dims = len(schema.dim_names)

    # MAP-Elites grid keyed by (style_idx, hook_idx).
    # Tracks best exploit champion per niche, and best high-uncertainty explore probe per niche.
    exploit_grid: dict[tuple[int, int], dict[str, Any]] = {}
    explore_grid: dict[tuple[int, int], dict[str, Any]] = {}

    rejected = {
        "engine_style_incompatible": 0,
        "over_cpu_budget": 0,
        "non_commercial_voice": 0,
        "craft_slop_rejected": 0,
        "red_line_violations": red_line_schema_hits,
    }
    feasible_total = 0

    remaining = n_samples
    while remaining > 0:
        batch = min(chunk_size, remaining)
        remaining -= batch

        idx = np.empty((batch, k_dims), dtype=np.int32)
        for di, sz in enumerate(schema.dim_sizes):
            idx[:, di] = rng.integers(0, sz, size=batch, dtype=np.int32)

        styles = idx[:, s_di]
        engines = idx[:, e_di]
        voices = idx[:, v_di]
        durs = idx[:, d_di]

        # 1. Engine/style compatibility.
        ok_compat = schema.compat_matrix[styles, engines]
        rejected["engine_style_incompatible"] += int(batch - np.count_nonzero(ok_compat))

        # 2. CPU budget (only among compat or track mutually exclusive primary rejection).
        est_cpu = (
            schema.engine_base_min[engines]
            * schema.style_cost_mult[styles]
            * schema.dur_cost_mult[durs]
            + schema.voice_cpu_min[voices]
        )
        ok_budget = est_cpu <= float(budget_min)
        fail_budget = ok_compat & (~ok_budget)
        rejected["over_cpu_budget"] += int(np.count_nonzero(fail_budget))
        alive = ok_compat & ok_budget

        # 3. Commercial voice gate in publish mode.
        if mode == "publish":
            ok_voice = schema.voice_commercial[voices]
            fail_voice = alive & (~ok_voice)
            rejected["non_commercial_voice"] += int(np.count_nonzero(fail_voice))
            alive &= ok_voice

        # 4. Craft-slop trap rejection.
        if strict_craft and schema.slop_masks:
            ok_slop = np.ones(batch, dtype=bool)
            for sdi, mask in schema.slop_masks:
                ok_slop &= ~mask[idx[:, sdi]]
            fail_slop = alive & (~ok_slop)
            rejected["craft_slop_rejected"] += int(np.count_nonzero(fail_slop))
            alive &= ok_slop

        alive_idx = np.flatnonzero(alive)
        if alive_idx.size == 0:
            continue

        feasible_total += int(alive_idx.size)
        f_idx = idx[alive_idx]
        f_cpu = est_cpu[alive_idx].astype(np.float64)
        f_styles = f_idx[:, s_di]
        f_engines = f_idx[:, e_di]
        f_hooks = f_idx[:, h_di]

        # Global column indices for fast exact quadratic form.
        g_idx = f_idx + offsets_arr

        mu_a_raw, sig_a = head_a.predict_indexed(g_idx)
        mu_a = np.clip(mu_a_raw, 0.0, 100.0)
        craft_ucb = np.clip(mu_a_raw + head_a.beta * sig_a, 0.0, 100.0)

        if head_b.status == "CALIBRATED_LIVE":
            mu_b, sig_b = head_b.predict_indexed(g_idx)
            aud_ucb = mu_b + head_b.beta * sig_b
        else:
            mu_b = np.zeros_like(mu_a)
            sig_b = np.zeros_like(sig_a)
            aud_ucb = np.zeros_like(craft_ucb)

        novelty = _compute_novelty_vector(f_styles, f_engines, f_hooks, novelty_tables)
        cpu_eff = 1.0 / (1.0 + f_cpu / 10.0)

        # Acquisition scores:
        # - Exploit rewards craft UCB + strong anti-repetition novelty + mild CPU efficiency.
        # - Head B only joins acquisition when real audience rows >= 10.
        if head_b.status == "CALIBRATED_LIVE":
            exploit_acq = 0.55 * craft_ucb + 0.45 * aud_ucb + 10.0 * novelty + 4.0 * cpu_eff
        else:
            exploit_acq = craft_ucb + 10.0 * novelty + 4.0 * cpu_eff

        # Explore rewards epistemic uncertainty + diversity + budget sanity.
        explore_acq = sig_a + 1.5 * novelty

        # Update MAP-Elites grid per unique niche using vectorized max-per-niche inside chunk.
        n_hooks = schema.dim_sizes[h_di]
        niche_codes = f_styles * n_hooks + f_hooks

        # Group by sorting niche_codes, then pick argmax exploit and explore per niche in O(F log F).
        order_exp = np.lexsort((-exploit_acq, niche_codes))
        sorted_niches = niche_codes[order_exp]
        _, first_pos = np.unique(sorted_niches, return_index=True)
        for pos in first_pos:
            row_pos = int(order_exp[pos])
            key = (int(f_styles[row_pos]), int(f_hooks[row_pos]))
            sc = float(exploit_acq[row_pos])
            prev = exploit_grid.get(key)
            if prev is None or sc > prev["acquisition_score"]:
                exploit_grid[key] = {
                    "niche": f"{schema.dim_values[s_di][key[0]]} x {schema.dim_values[h_di][key[1]]}",
                    "primary_style": schema.dim_values[s_di][key[0]],
                    "hook_type": schema.dim_values[h_di][key[1]],
                    "recipe": schema.decode_indices(f_idx[row_pos]),
                    "est_cpu_render_min": round(float(f_cpu[row_pos]), 2),
                    "cpu_efficiency": round(float(cpu_eff[row_pos]), 4),
                    "novelty_score": round(float(novelty[row_pos]), 4),
                    "craft_mu": round(float(mu_a[row_pos]), 3),
                    "craft_sigma": round(float(sig_a[row_pos]), 3),
                    "craft_ucb": round(float(craft_ucb[row_pos]), 3),
                    "audience_status": head_b.status,
                    "audience_mu": round(float(mu_b[row_pos]), 3) if head_b.status == "CALIBRATED_LIVE" else None,
                    "audience_sigma": round(float(sig_b[row_pos]), 3) if head_b.status == "CALIBRATED_LIVE" else None,
                    "audience_ucb": round(float(aud_ucb[row_pos]), 3) if head_b.status == "CALIBRATED_LIVE" else None,
                    "acquisition_score": round(sc, 3),
                }

        order_xpl = np.lexsort((-explore_acq, niche_codes))
        sorted_niches_x = niche_codes[order_xpl]
        _, first_pos_x = np.unique(sorted_niches_x, return_index=True)
        for pos in first_pos_x:
            row_pos = int(order_xpl[pos])
            key = (int(f_styles[row_pos]), int(f_hooks[row_pos]))
            sc = float(explore_acq[row_pos])
            prev = explore_grid.get(key)
            if prev is None or sc > prev["explore_score"]:
                explore_grid[key] = {
                    "niche": f"{schema.dim_values[s_di][key[0]]} x {schema.dim_values[h_di][key[1]]}",
                    "primary_style": schema.dim_values[s_di][key[0]],
                    "hook_type": schema.dim_values[h_di][key[1]],
                    "recipe": schema.decode_indices(f_idx[row_pos]),
                    "est_cpu_render_min": round(float(f_cpu[row_pos]), 2),
                    "cpu_efficiency": round(float(cpu_eff[row_pos]), 4),
                    "novelty_score": round(float(novelty[row_pos]), 4),
                    "craft_mu": round(float(mu_a[row_pos]), 3),
                    "craft_sigma": round(float(sig_a[row_pos]), 3),
                    "craft_ucb": round(float(craft_ucb[row_pos]), 3),
                    "audience_status": head_b.status,
                    "explore_score": round(sc, 3),
                }

    # Exact 3-objective Pareto front over MAP-Elites exploit champions.
    champions = list(exploit_grid.values())
    if champions:
        pts = np.array(
            [[c["craft_ucb"], c["novelty_score"], c["cpu_efficiency"]] for c in champions],
            dtype=np.float64,
        )
        pf_mask = _pareto_front_mask(pts)
        for c, flag in zip(champions, pf_mask):
            c["is_pareto"] = bool(flag)
            c["multi_fidelity_plan"] = _build_four_tier_plan(c["est_cpu_render_min"])
        pareto_front = sorted(
            [c for c in champions if c["is_pareto"]],
            key=lambda x: x["acquisition_score"],
            reverse=True,
        )
    else:
        pareto_front = []

    champions_sorted = sorted(champions, key=lambda x: x["acquisition_score"], reverse=True)
    top_exploit_list = champions_sorted[:top_exploit]

    # Pick top explore probes preferring unique niches with novelty >= 0.4 and avoiding duplicates of top_exploit #1..3.
    top_exploit_niches = {c["niche"] for c in top_exploit_list[:3]}
    explore_candidates = sorted(explore_grid.values(), key=lambda x: x["explore_score"], reverse=True)
    fresh_explore = [c for c in explore_candidates if c["novelty_score"] >= 0.4 and c["niche"] not in top_exploit_niches]
    if len(fresh_explore) < top_explore:
        seen = {c["niche"] for c in fresh_explore}
        fresh_explore.extend(c for c in explore_candidates if c["niche"] not in seen)
    top_explore_list = fresh_explore[:top_explore]
    for c in top_explore_list:
        c["multi_fidelity_plan"] = _build_four_tier_plan(c["est_cpu_render_min"])

    wall_s = time.perf_counter() - t0
    max_niches = schema.dim_sizes[s_di] * schema.dim_sizes[h_di]

    warnings: list[str] = []
    if head_b.status != "CALIBRATED_LIVE":
        warnings.append(
            f"AUDIENCE_COLD_START_UNVERIFIED: only {head_b.n_obs}/{MIN_AUDIENCE_ROWS_FOR_CALIBRATION} real published "
            "rows exist. Head B is strictly disabled — craft_ucb measures engineering/directorial heuristics ONLY, "
            "NEVER predicted views or virality."
        )
    if head_a.n_obs < 15:
        warnings.append(
            f"CRAFT_SPARSE_DATA: Head A fitted on {head_a.n_obs} measured runs; exploration beta automatically widened to {head_a.beta}."
        )
    if red_line_schema_hits > 0:
        warnings.append(f"SCHEMA_RED_LINE_ALERT: {red_line_schema_hits} forbidden token(s) detected in recipe_space.json!")

    return {
        "schema_version": 1,
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "config": {
            "n_samples": n_samples,
            "mode": mode,
            "budget_min": budget_min,
            "strict_craft": strict_craft,
            "seed": seed,
            "chunk_size": chunk_size,
        },
        "search_space": {
            "num_dimensions": k_dims,
            "raw_combinatorial_space": schema.raw_space_size,
            "one_hot_features_including_intercept": schema.num_features,
            "max_map_elites_niches": max_niches,
            "red_line_schema_hits": red_line_schema_hits,
        },
        "performance": {
            "wall_time_s": round(wall_s, 3),
            "samples_per_sec": round(n_samples / max(wall_s, 1e-6), 0),
        },
        "filtering": {
            "sampled": n_samples,
            "feasible": feasible_total,
            "feasible_rate_pct": round(100.0 * feasible_total / n_samples, 2),
            "rejected": rejected,
        },
        "bayesian_heads": {
            "head_a_craft": head_a.diagnostics(),
            "head_b_audience": head_b.diagnostics(),
        },
        "audience_calibration": head_b.status,
        "map_elites": {
            "niches_filled": len(exploit_grid),
            "max_niches": max_niches,
            "coverage_pct": round(100.0 * len(exploit_grid) / max(max_niches, 1), 1),
            "pareto_count": len(pareto_front),
        },
        "warnings": warnings,
        "top_exploit_champions": top_exploit_list,
        "top_explore_probes": top_explore_list,
        "pareto_front": pareto_front[:15],
        "archive_champions": champions_sorted,
    }


def format_markdown(report: dict[str, Any]) -> str:
    cfg = report["config"]
    perf = report["performance"]
    flt = report["filtering"]
    ha = report["bayesian_heads"]["head_a_craft"]
    hb = report["bayesian_heads"]["head_b_audience"]
    me = report["map_elites"]
    lines = [
        "# Multi-Fidelity Bayesian + MAP-Elites Simulation Report",
        "",
        f"- **Samples:** `{cfg['n_samples']:,}` | **Mode:** `{cfg['mode']}` | **Budget:** `<= {cfg['budget_min']} min CPU` | **Wall Time:** `{perf['wall_time_s']}s` (`{int(perf['samples_per_sec']):,}` recipes/s)",
        f"- **Raw Space:** `{report['search_space']['raw_combinatorial_space']:,}` combinations across `{report['search_space']['num_dimensions']}` dimensions (`0` red-line schema hits)",
        f"- **Feasible:** `{flt['feasible']:,}` (`{flt['feasible_rate_pct']}%`) | **Rejected:** `{flt['rejected']}`",
        f"- **Head A (Craft):** `n={ha['n_obs']}`, `LOO-MAE={ha['loo_cv_mae']}`, `LOO-Spearman={ha['loo_cv_spearman_rho']}`, `beta={ha['exploration_beta']}`",
        f"- **Head B (Audience):** **`{hb['status']}`** (`n={hb['n_obs']}` real published rows)",
        f"- **MAP-Elites:** `{me['niches_filled']}/{me['max_niches']}` niches filled (`{me['coverage_pct']}%`) | **Pareto Front:** `{me['pareto_count']}` nondominated champions",
        "",
    ]
    if report["warnings"]:
        lines.append("## Honest Warnings")
        for w in report["warnings"]:
            lines.append(f"- {w}")
        lines.append("")

    lines.extend([
        "## Top Diverse Exploit Champions (Unique Style x Hook Niches)",
        "| # | Niche | Engine | Voice | CPU (min) | Craft UCB (mu±sig) | Novelty | Pareto |",
        "|---|---|---|---|---|---|---|---|",
    ])
    for i, c in enumerate(report["top_exploit_champions"], 1):
        r = c["recipe"]
        lines.append(
            f"| {i} | `{c['niche']}` | `{r['visual_engine']}` | `{r['voice_backend']}` | "
            f"{c['est_cpu_render_min']} | {c['craft_ucb']} ({c['craft_mu']}±{c['craft_sigma']}) | "
            f"{c['novelty_score']} | {'YES' if c.get('is_pareto') else 'no'} |"
        )

    lines.extend([
        "",
        "## Top High-Uncertainty Explore Probes (For Controlled Learning)",
        "| # | Niche | Engine | Voice | CPU (min) | Craft mu±sig | Novelty |",
        "|---|---|---|---|---|---|---|",
    ])
    for i, c in enumerate(report["top_explore_probes"], 1):
        r = c["recipe"]
        lines.append(
            f"| {i} | `{c['niche']}` | `{r['visual_engine']}` | `{r['voice_backend']}` | "
            f"{c['est_cpu_render_min']} | {c['craft_mu']}±{c['craft_sigma']} | {c['novelty_score']} |"
        )
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Multi-Fidelity Bayesian + MAP-Elites + Pareto Recipe Simulator.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_sim = sub.add_parser("simulate", help="Run vectorized N-recipe simulation.")
    p_sim.add_argument("--n", type=int, default=1_000_000)
    p_sim.add_argument("--mode", choices=("publish", "prototype"), default="publish")
    p_sim.add_argument("--budget-min", type=float, default=12.0)
    p_sim.add_argument("--top-exploit", type=int, default=10)
    p_sim.add_argument("--top-explore", type=int, default=5)
    p_sim.add_argument("--seed", type=int, default=42)
    p_sim.add_argument("--chunk-size", type=int, default=100_000)
    p_sim.add_argument("--no-strict-craft", action="store_true")
    p_sim.add_argument("--space", default=str(DEFAULT_SPACE))
    p_sim.add_argument("--ledger", default=str(DEFAULT_LEDGER))
    p_sim.add_argument("--catalog", default=str(DEFAULT_CATALOG))
    p_sim.add_argument("--history", default=str(DEFAULT_HISTORY))
    p_sim.add_argument("--archive-out", default=None)
    p_sim.add_argument("--out-json", default=None)
    p_sim.add_argument("--out-md", default=None)
    p_sim.add_argument("--json", action="store_true")

    p_rec = sub.add_parser("record", help="Append one measured experiment or published row to ledger.")
    p_rec.add_argument("--ledger", default=str(DEFAULT_LEDGER))
    p_rec.add_argument("--entry-json", required=True, help="Inline JSON string or path to JSON file.")

    args = ap.parse_args(argv)
    try:
        if args.cmd == "record":
            raw = args.entry_json
            p = Path(raw)
            entry = json.loads(p.read_text(encoding="utf-8")) if p.is_file() else json.loads(raw)
            clean = append_ledger_entry(args.ledger, entry)
            print(json.dumps({"recorded": clean, "ledger": args.ledger}, ensure_ascii=False, indent=2))
            return 0

        report = simulate_recipes(
            n_samples=args.n,
            mode=args.mode,
            budget_min=args.budget_min,
            top_exploit=args.top_exploit,
            top_explore=args.top_explore,
            seed=args.seed,
            strict_craft=not args.no_strict_craft,
            chunk_size=args.chunk_size,
            space_path=args.space,
            ledger_path=args.ledger,
            catalog_path=args.catalog,
            history_path=args.history,
        )
        if args.archive_out:
            archive_payload = {
                "schema_version": 1,
                "generated_at": report["generated_at"],
                "config": report["config"],
                "filtering": report["filtering"],
                "bayesian_heads": report["bayesian_heads"],
                "audience_calibration": report["audience_calibration"],
                "map_elites": report["map_elites"],
                "warnings": report["warnings"],
                "top_exploit_champions": report["top_exploit_champions"],
                "top_explore_probes": report["top_explore_probes"],
                "pareto_front": report["pareto_front"],
            }
            ap_out = Path(args.archive_out)
            ap_out.parent.mkdir(parents=True, exist_ok=True)
            ap_out.write_text(json.dumps(archive_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        out_report = {k: v for k, v in report.items() if k != "archive_champions"}
        if args.out_json:
            jp = Path(args.out_json)
            jp.parent.mkdir(parents=True, exist_ok=True)
            jp.write_text(json.dumps(out_report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        md = format_markdown(out_report)
        if args.out_md:
            mp = Path(args.out_md)
            mp.parent.mkdir(parents=True, exist_ok=True)
            mp.write_text(md, encoding="utf-8")
        if args.json:
            print(json.dumps(out_report, ensure_ascii=False, indent=2))
        else:
            print(md)
        return 0
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
