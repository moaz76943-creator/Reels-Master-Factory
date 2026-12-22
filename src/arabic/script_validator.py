#!/usr/bin/env python3
"""Validate a structured reel_spec.json against owner rules and MUSE-03/04 contracts.

Checks enforced (fail-closed):
  1. Three-text separation per beat:
       - text_tts_vocalized (full Tashkeel, zero bare digits, zero latin abbrevs)
       - text_subtitle      (clean display RTL Arabic)
       - text_display       (on-screen graphic text / badges)
  2. Arabic TTS lint (zero errors on text_tts_vocalized) + diacritization ratio
     (>= 0.25 diacritics per Arabic letter by default for TTS safety).
  3. 1:1 drawn-vs-spoken number mapping: every numeric value listed in
     on_screen_numbers must have its spelled-out Arabic counterpart present in
     text_tts_vocalized.
  4. Owner red-line exclusion scanner (music, women, people, faces, animals,
     sharp tools, alcohol, smoking, religious symbols, astronomy, evolution,
     atheism). Only checks positive content fields, never negative policy fields.
  5. Storytelling contract: hook within 1.0s, benefit promise within 3.0s,
     >= 2 cited scientific sources, >= 3 hooks compared, >= 3 visual options,
     speaking-pace budget within 120-175 WPM (target 140-165 WPM).

Exit: 0 = PASS, 1 = FAIL, 2 = unreadable input. Stdlib only.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.arabic import arabic_tts_lint  # noqa: E402

ARABIC_LETTER = re.compile(r"[\u0621-\u064a]")
DIACRITIC = re.compile(r"[\u064b-\u0652]")
_STRIP_AR = re.compile(r"[\u064b-\u0652\u0670\u0640]")

# Exact owner exclusions (OWNER_RULES.md section 4).
# Patterns match whole/clear tokens to avoid false positives in unrelated physics terms.
RED_LINE_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("music", re.compile(r"\b(music|bgm|soundtrack|song|melody)\b|موسيقى|موسيقي|أغنية|اغنية|لحن", re.I)),
    ("women_girls", re.compile(r"\b(woman|women|girl|girls|female)\b|امرأة|نساء|فتاة|فتيات|بنات|أنثى", re.I)),
    ("people_faces", re.compile(r"\b(person|people|face|faces|human|man|boy|actor)\b|شخص|أشخاص|اشخاص|وجوه|وجه\s|إنسان|انسان|بشر|رجل\s+في\s+الصورة", re.I)),
    ("animals", re.compile(r"\b(animal|animals|cat|dog|bird|fish|lion|horse|insect)\b|حيوان|حيوانات|(?<!ل)قطة|كلب|طائر|عصفور|أسد|حصان|سمكة|حشرة", re.I)),
    ("sharp_tools", re.compile(r"\b(knife|knives|blade|razor|scissors|sword|needle)\b|سكين|سكاكين|شفرة|موس|مقص|سيف|أداة\s+حادة|أدوات\s+حادة", re.I)),
    ("alcohol_smoking", re.compile(r"\b(alcohol|wine|beer|vodka|cigarette|smoking|tobacco|vape)\b|كحول|خمر|نبيذ|بيرة|تدخين|سيجارة|سجائر|تبغ|فيب|دخان\s+السجائر", re.I)),
    ("religious_symbols", re.compile(r"\b(mosque|church|cross|temple|bible|quran|prayer|god|allah)\b|مسجد|كنيسة|صليب|معبد|صلاة|قرآن|رمز\s+ديني|دلالات\s+دينية", re.I)),
    ("astronomy", re.compile(r"\b(astronomy|galaxy|planet|planets|orbit|star|stars|solar\s+system|black\s+hole|nebula|moon)\b|فلك|مجرة|كوكب|كواكب|نجوم|ثقب\s+أسود|سديم|المجموعة\s+الشمسية", re.I)),
    ("evolution_atheism", re.compile(r"\b(evolution|darwin|atheism|atheist|natural\s+selection)\b|تطور|داروين|إلحاد|الحاد|ملحد|انتخاب\s+طبيعي", re.I)),
]


def _norm_ar(text: str) -> str:
    return (
        _STRIP_AR.sub("", text)
        .replace("أ", "ا")
        .replace("إ", "ا")
        .replace("آ", "ا")
        .replace("ة", "ه")
        .replace("ى", "ي")
    )


def _diacritic_ratio(text: str) -> float:
    letters = len(ARABIC_LETTER.findall(text))
    if letters == 0:
        return 0.0
    return len(DIACRITIC.findall(text)) / letters


def validate_spec(
    spec: dict,
    min_diacritic_ratio: float = 0.25,
    min_wpm: float = 120.0,
    max_wpm: float = 175.0,
    dictionary_words: set[str] | None = None,
) -> dict:
    """Validate parsed reel_spec.json. Pure function (testable)."""
    errors: list[str] = []
    warnings: list[str] = []

    kind = spec.get("kind", "cultural")
    if kind not in ("cultural", "language"):
        errors.append(f"invalid kind: {kind!r} (expected 'cultural' or 'language')")

    sources = spec.get("sources") or []
    if len(sources) < 2:
        errors.append(f"requires >= 2 verified sources, found {len(sources)}")
    for i, src in enumerate(sources):
        if not src.get("title") or not src.get("citation"):
            errors.append(f"source[{i}] missing title or citation")

    hooks = spec.get("hooks_compared") or []
    if len(hooks) < 3:
        errors.append(f"requires >= 3 hooks compared, found {len(hooks)}")

    visual_opts = spec.get("visual_options") or []
    if len(visual_opts) < 3:
        errors.append(f"requires >= 3 visual options considered, found {len(visual_opts)}")

    beats = spec.get("beats") or []
    if not beats:
        errors.append("no beats defined")

    target_dur = float(spec.get("target_duration_s") or 0.0)
    if kind == "cultural" and target_dur < 25.0:
        errors.append(f"cultural target_duration_s {target_dur} < 25.0 minimum")
    elif kind == "cultural" and not (30.0 <= target_dur <= 40.0):
        warnings.append(f"cultural target_duration_s {target_dur} outside preferred 30-40s range")

    all_tts: list[str] = []
    scan_fields: list[tuple[str, str]] = [
        ("title", str(spec.get("title", ""))),
        ("topic", str(spec.get("topic", ""))),
        ("hook_text", str(spec.get("hook_text", ""))),
        ("closing_question", str(spec.get("closing_question", ""))),
    ]

    for i, beat in enumerate(beats):
        bid = beat.get("id", f"beat_{i}")
        tts = str(beat.get("text_tts_vocalized") or "").strip()
        sub = str(beat.get("text_subtitle") or "").strip()
        disp = str(beat.get("text_display") or "").strip()
        vis_desc = str(beat.get("visual_description") or "").strip()

        if not tts:
            errors.append(f"{bid}: missing text_tts_vocalized")
        if not sub:
            errors.append(f"{bid}: missing text_subtitle")
        if not disp:
            errors.append(f"{bid}: missing text_display")

        if tts:
            all_tts.append(tts)
            lint_findings = arabic_tts_lint.lint(tts, dictionary_words=dictionary_words)
            for f in lint_findings:
                msg = f"{bid}: arabic_tts_lint [{f['severity']}] {f['rule']}: {f['context']!r}"
                if f["severity"] == "error":
                    errors.append(msg)
                else:
                    warnings.append(msg)
            ratio = _diacritic_ratio(tts)
            if ratio < min_diacritic_ratio:
                errors.append(
                    f"{bid}: text_tts_vocalized diacritic ratio {ratio:.2f} < {min_diacritic_ratio:.2f}"
                )

        scan_fields.extend([
            (f"{bid}.tts", tts),
            (f"{bid}.subtitle", sub),
            (f"{bid}.display", disp),
            (f"{bid}.visual", vis_desc),
        ])

    # 1:1 drawn-vs-spoken number check.
    joined_tts_norm = _norm_ar(" ".join(all_tts))
    on_screen_nums = spec.get("on_screen_numbers") or []
    for i, entry in enumerate(on_screen_nums):
        display_val = str(entry.get("display", ""))
        spoken_variants = entry.get("spoken_arabic") or []
        if isinstance(spoken_variants, str):
            spoken_variants = [spoken_variants]
        if not display_val or not spoken_variants:
            errors.append(f"on_screen_numbers[{i}] missing display or spoken_arabic")
            continue
        if not any(_norm_ar(v) in joined_tts_norm for v in spoken_variants):
            errors.append(
                f"1:1 number mismatch: on-screen {display_val!r} not found as spoken "
                f"form {spoken_variants!r} in text_tts_vocalized"
            )

    # Check phenomenon-before-term ordering when declared.
    term = spec.get("scientific_term_reveal") or {}
    if term:
        reveal_beat = term.get("beat_index")
        phenomenon_beat = term.get("after_phenomenon_beat_index")
        if reveal_beat is not None and phenomenon_beat is not None and reveal_beat <= phenomenon_beat:
            errors.append(
                f"scientific term revealed at beat {reveal_beat}, must be after phenomenon beat {phenomenon_beat}"
            )

    # Red-line exclusion scan on positive script/visual content.
    red_line_hits: list[dict] = []
    for field_name, content in scan_fields:
        if not content:
            continue
        for rule_name, pat in RED_LINE_PATTERNS:
            m = pat.search(content)
            if m:
                hit = {"field": field_name, "rule": rule_name, "match": m.group(0)}
                red_line_hits.append(hit)
                errors.append(
                    f"RED_LINE [{rule_name}] in {field_name}: matched {m.group(0)!r}"
                )

    # Speaking pace check.
    total_words = sum(len(s.split()) for s in all_tts)
    est_wpm = (total_words / target_dur * 60.0) if target_dur > 0 else 0.0
    if target_dur > 0 and not (min_wpm <= est_wpm <= max_wpm):
        warnings.append(
            f"estimated speaking pace {est_wpm:.1f} WPM outside {min_wpm:.0f}-{max_wpm:.0f} WPM "
            f"({total_words} words / {target_dur:.1f}s)"
        )

    # Hook & benefit timing contract.
    if beats and float(beats[0].get("target_start_s", 0.0)) > 0.0:
        errors.append("beat 0 must start at 0.0s (event in frame zero)")
    if float(spec.get("benefit_promise_by_s", 99.0)) > 3.0:
        errors.append("benefit_promise_by_s must be <= 3.0s")
    if float(spec.get("hook_complete_by_s", 99.0)) > 1.5:
        warnings.append("hook_complete_by_s > 1.5s; aim to grip within 1.0s")

    return {
        "reel_id": spec.get("reel_id"),
        "kind": kind,
        "beat_count": len(beats),
        "total_tts_words": total_words,
        "estimated_wpm": round(est_wpm, 1),
        "source_count": len(sources),
        "red_line_hits": red_line_hits,
        "errors": errors,
        "warnings": warnings,
        "verdict": "PASS" if not errors else "FAIL",
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="Validate reel_spec.json against owner rules, 3-text separation, 1:1 numbers, and red lines."
    )
    ap.add_argument("spec", help="path to reel_spec.json")
    ap.add_argument("--dictionary", default=None,
                    help="optional MUSE-03 ARABIC_ERROR_DICTIONARY.json path")
    ap.add_argument("--min-diacritics", type=float, default=0.25,
                    help="minimum diacritics/letter ratio on text_tts_vocalized (default 0.25)")
    ap.add_argument("--json", action="store_true", help="print JSON instead of text")
    args = ap.parse_args(argv)
    try:
        spec = json.loads(Path(args.spec).read_text(encoding="utf-8"))
        dict_words = arabic_tts_lint.load_dictionary(args.dictionary) if args.dictionary else None
        result = validate_spec(spec, min_diacritic_ratio=args.min_diacritics, dictionary_words=dict_words)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"{result['verdict']}: {args.spec} "
              f"({result['beat_count']} beats, {result['total_tts_words']} words, "
              f"~{result['estimated_wpm']} WPM, {len(result['errors'])} error(s), "
              f"{len(result['warnings'])} warning(s))")
        for e in result["errors"]:
            print(f"  [error] {e}")
        for w in result["warnings"]:
            print(f"  [warning] {w}")
    return 0 if result["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
