#!/usr/bin/env python3
"""Validate a 30-section reel scorecard. No averaging away a weak section.

Rules (fixed pipeline policy):
  * every one of the 30 sections must be scored 0-100;
  * section > 80        -> section passes;
  * section 70-80       -> rework (fix and re-score);
  * section < 70        -> reject;
  * any red-line violation -> reject outright, whatever the scores;
  * the mean is reported for information only and never compensates:
    one section at 69 rejects the reel even if the mean is 95.

Input JSON, either shape:
  {"scores": {"hook_strength": 88, ...}, "red_line_violations": ["music"]}
  {"sections": [{"name": "hook_strength", "score": 88}, ...],
   "red_lines": []}
Use --template to print a blank scorecard with all 30 sections.

Exit: 0 = ACCEPT, 1 = REWORK or REJECT, 2 = malformed input. Stdlib only.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# (english_key, arabic_label) — the 30 fixed sections.
SECTIONS: list[tuple[str, str]] = [
    ("hook_strength", "قوة الخطّاف"),
    ("hook_first_2s", "الخطّاف في أول ثانيتين"),
    ("curiosity_question", "سؤال الفضول"),
    ("explanation_clarity", "وضوح الشرح"),
    ("explanation_early", "بدء الشرح مبكراً"),
    ("fact_accuracy", "دقة المعلومة"),
    ("fact_sourcing", "توثيق المعلومة"),
    ("script_flow", "انسياب النص"),
    ("fun_throughout", "المتعة طوال الفيديو"),
    ("pacing", "الإيقاع"),
    ("visual_motion", "الحركة البصرية المستمرة"),
    ("visual_change_cadence", "تغيّر بصري كل ~2.5 ثانية"),
    ("transitions", "الانتقالات"),
    ("composition", "التكوين البصري"),
    ("typography", "الخطوط والنصوص"),
    ("color_contrast", "تباين الألوان"),
    ("first_frame", "الإطار الأول"),
    ("voice_pronunciation", "نطق الصوت"),
    ("voice_quality", "جودة الصوت"),
    ("audio_loudness", "مستوى الصوت -14 LUFS"),
    ("silence_gaps", "غياب الصمت الميت"),
    ("sfx_cleanliness", "نظافة المؤثرات الصوتية"),
    ("caption_sync", "مزامنة الترجمة"),
    ("caption_karaoke", "كاراوكي 2-3 كلمات"),
    ("duration_fit", "ملاءمة المدة"),
    ("technical_spec", "المواصفات التقنية 1080x1920/30fps"),
    ("content_safety", "سلامة المحتوى والخطوط الحمراء"),
    ("seamless_loop", "الحلقة السلسة"),
    ("comment_question", "سؤال التعليقات"),
    ("overall_retention", "الاحتفاظ بالمشاهد إجمالاً"),
]
SECTION_KEYS = [k for k, _ in SECTIONS]
PASS_ABOVE, REWORK_AT_LEAST = 80, 70


def normalise(data: dict) -> tuple[dict, list]:
    if isinstance(data.get("scores"), dict):
        scores = dict(data["scores"])
    elif isinstance(data.get("sections"), list):
        scores = {s["name"]: s["score"] for s in data["sections"]}
    else:
        raise ValueError("input needs a 'scores' object or a 'sections' list")
    red = data.get("red_line_violations", data.get("red_lines", []))
    if not isinstance(red, list):
        raise ValueError("red_line_violations must be a list")
    return scores, red


def validate(data: dict) -> dict:
    """Judge a scorecard. Pure function (testable)."""
    scores, red_lines = normalise(data)
    problems: list[str] = []
    missing = [k for k in SECTION_KEYS if k not in scores]
    unknown = [k for k in scores if k not in SECTION_KEYS]
    if missing:
        problems.append(f"missing sections: {', '.join(missing)}")
    if unknown:
        problems.append(f"unknown sections: {', '.join(unknown)}")
    numeric = {}
    for key, value in scores.items():
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            problems.append(f"{key}: score is not a number: {value!r}")
        elif not 0 <= value <= 100:
            problems.append(f"{key}: score {value} outside 0-100")
        else:
            numeric[key] = float(value)
    rework = sorted(k for k, v in numeric.items()
                    if REWORK_AT_LEAST <= v <= PASS_ABOVE)
    rejected = sorted(k for k, v in numeric.items() if v < REWORK_AT_LEAST)
    mean = round(sum(numeric.values()) / len(numeric), 2) if numeric else None
    if red_lines:
        verdict = "REJECT_RED_LINE"
    elif problems or rejected:
        verdict = "REJECT"
    elif rework:
        verdict = "REWORK"
    else:
        verdict = "ACCEPT"
    return {"verdict": verdict, "mean_score_info_only": mean,
            "rework_sections": rework, "rejected_sections": rejected,
            "red_line_violations": red_lines, "problems": problems,
            "section_count": len(numeric)}


def template() -> dict:
    return {"scores": {k: None for k in SECTION_KEYS},
            "red_line_violations": [],
            "_labels_ar": {k: ar for k, ar in SECTIONS}}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="Validate a 30-section scorecard (>80 pass, 70-80 rework, "
                    "<70 reject, red line = reject, no mean compensation).")
    ap.add_argument("file", nargs="?", help="scorecard JSON file")
    ap.add_argument("--template", action="store_true",
                    help="print a blank 30-section scorecard and exit")
    ap.add_argument("--json", action="store_true", help="print JSON instead of text")
    args = ap.parse_args(argv)
    if args.template:
        print(json.dumps(template(), ensure_ascii=False, indent=2))
        return 0
    if not args.file:
        ap.error("a scorecard file is required (or use --template)")
    try:
        result = validate(json.loads(Path(args.file).read_text(encoding="utf-8")))
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"{result['verdict']}  (mean {result['mean_score_info_only']}, "
              f"information only — never compensates)")
        for label, items in (("red lines", result["red_line_violations"]),
                             ("rejected (<70)", result["rejected_sections"]),
                             ("rework (70-80)", result["rework_sections"]),
                             ("problems", result["problems"])):
            for item in items:
                print(f"  {label}: {item}")
    return 0 if result["verdict"] == "ACCEPT" else 1


if __name__ == "__main__":
    sys.exit(main())
