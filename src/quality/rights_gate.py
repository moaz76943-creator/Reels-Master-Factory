#!/usr/bin/env python3
"""Fail-closed 6-layer rights gate implementing Owner Rule A5.

Separates licensing layers explicitly so code license never masks weights,
training data, reference audio, voice identity, or output restrictions:
  1. code
  2. weights_or_service
  3. training_data
  4. reference_voice
  5. voice_identity
  6. output

Hard-banned voices (ALL modes including prototype):
  piper, tiny_voca, supertonic, taim, xtts, fasih_cpml

Modes:
  * publish   : FAIL-CLOSED unless every asset has commercial_eligible == true,
                zero UNKNOWN layers where commercial permission is required,
                and voice has owner_listening_approved == true.
  * prototype : permits unproven prototype voices (e.g. edge_tts_prototype or
                silent_master) ONLY when explicitly stamped
                commercial_eligible == false and publish_blocked == true, and
                no hard-banned voices or unlicensed visual/font assets exist.

Exit: 0 = PASS, 1 = BLOCKED/FAIL, 2 = unreadable input. Stdlib only.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

BANNED_VOICE_IDS = (
    "piper",
    "tiny_voca",
    "tiny-voca",
    "tinyvoca",
    "supertonic",
    "taim",
    "xtts",
    "fasih_cpml",
    "fasih-tts-v1",
    "habibi_nc",
)
PROTOTYPE_VOICE_IDS = ("edge_tts_prototype", "silent_master", "waiting_for_voice")
VOICE_LAYERS = ("code", "weights_or_service", "training_data",
                "reference_voice", "voice_identity", "output")


def _is_banned(text: str) -> str | None:
    low = text.lower()
    for banned in BANNED_VOICE_IDS:
        if banned in low:
            return banned
    return None


def evaluate_manifest(manifest: dict, mode: str = "publish") -> dict:
    """Validate rights_manifest.json for 'publish' or 'prototype' mode."""
    if mode not in ("publish", "prototype"):
        raise ValueError(f"invalid mode: {mode!r}")

    blockers: list[str] = []
    warnings: list[str] = []

    voice = manifest.get("voice") or {}
    if not voice:
        blockers.append("missing 'voice' section in rights manifest")
    else:
        voice_blob = " ".join(str(voice.get(k, "")) for k in ("engine_id", "voice_name", "provider"))
        banned_hit = _is_banned(voice_blob)
        if banned_hit:
            blockers.append(f"HARD_BANNED voice detected ({banned_hit!r}): forbidden in all modes")

        engine_id = str(voice.get("engine_id", "")).lower()
        layers = voice.get("layers") or {}
        for layer in VOICE_LAYERS:
            val = layers.get(layer)
            if not val:
                blockers.append(f"voice.layers.{layer} is missing")
            elif str(val).upper().startswith("UNKNOWN"):
                msg = f"voice.layers.{layer} is UNKNOWN"
                if mode == "publish":
                    blockers.append(msg)
                else:
                    warnings.append(msg)

        comm = voice.get("commercial_eligible")
        pub_blocked = voice.get("publish_blocked")
        owner_approved = voice.get("owner_listening_approved")

        if mode == "publish":
            if comm is not True:
                blockers.append(
                    f"voice commercial_eligible={comm!r} (must be true for publish/monetization)"
                )
            if pub_blocked is True:
                blockers.append("voice is marked publish_blocked=true")
            if owner_approved is not True:
                blockers.append("voice owner_listening_approved!=true (Saleem must hear & approve)")
            if engine_id in PROTOTYPE_VOICE_IDS:
                blockers.append(f"prototype voice engine {engine_id!r} cannot be published commercially")
        else:
            # Prototype mode: refuse deceptive labeling of unproven voices.
            if engine_id in PROTOTYPE_VOICE_IDS:
                if comm is not False or pub_blocked is not True:
                    blockers.append(
                        f"prototype engine {engine_id!r} must stamp commercial_eligible=false and publish_blocked=true"
                    )
            elif comm is not True:
                warnings.append("non-prototype voice has commercial_eligible != true")
            if owner_approved is not True:
                warnings.append("voice pending owner human listening approval")

    # Fonts, SFX, visuals, sources.
    for group in ("fonts", "sfx", "visuals"):
        items = manifest.get(group) or []
        if not items:
            blockers.append(f"missing {group!r} asset entries")
        for i, item in enumerate(items):
            name = item.get("name", f"{group}[{i}]")
            lic = str(item.get("license", "")).strip()
            if not lic or lic.upper() == "UNKNOWN":
                blockers.append(f"{group}:{name} license is missing or UNKNOWN")
            if item.get("commercial_eligible") is not True:
                if mode == "publish":
                    blockers.append(f"{group}:{name} commercial_eligible!=true")
                else:
                    warnings.append(f"{group}:{name} commercial_eligible!=true")
            kind_low = str(item.get("kind", "")).lower()
            is_non_music = ("non_music" in kind_low or "non-music" in kind_low or "no_music" in kind_low)
            if not is_non_music and ("music" in kind_low or "bgm" in kind_low or "song" in kind_low):
                blockers.append(f"{group}:{name} violates zero-music red line")

    sources = manifest.get("script_sources") or []
    if len(sources) < 2:
        blockers.append(f"requires >= 2 documented script_sources, found {len(sources)}")

    verdict = "PASS" if not blockers else ("BLOCKED" if mode == "publish" else "FAIL")
    return {
        "reel_id": manifest.get("reel_id"),
        "mode": mode,
        "voice_engine": (voice or {}).get("engine_id"),
        "voice_commercial_eligible": (voice or {}).get("commercial_eligible"),
        "owner_listening_approved": (voice or {}).get("owner_listening_approved"),
        "blockers": blockers,
        "warnings": warnings,
        "verdict": verdict,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="Fail-closed 6-layer rights gate for Reels-Master-Factory manifests."
    )
    ap.add_argument("manifest", help="path to rights_manifest.json")
    ap.add_argument("--mode", choices=("publish", "prototype"), default="publish",
                    help="publish (strict commercial gate) or prototype (blocks banned/unlabeled only)")
    ap.add_argument("--json", action="store_true", help="print JSON instead of text")
    args = ap.parse_args(argv)
    try:
        manifest = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
        result = evaluate_manifest(manifest, mode=args.mode)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"{result['verdict']} ({args.mode}): {args.manifest} "
              f"[voice={result['voice_engine']}, comm={result['voice_commercial_eligible']}]")
        for b in result["blockers"]:
            print(f"  [blocker] {b}")
        for w in result["warnings"]:
            print(f"  [warning] {w}")
    return 0 if result["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
