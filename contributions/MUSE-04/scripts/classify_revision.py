#!/usr/bin/env python3
"""MUSE-04 revision: classify every REELS_INDEX record into Astra classes A-E
and recompute statistics per class and per original category.

Mapping rules (applied to the canonical/unique record; duplicates inherit the
class of their duplicate_of_id target and are flagged, per revision task):

  Precedence order (first match wins):
  1. D raw material/visual asset:
       category == third_party_stock_footage_not_our_reel
       (equivalently owner_status == THIRD_PARTY_STOCK_NOT_OUR_REEL)
  2. E synthetic engineering test:
       category in {test_or_preview, voice_test}
  3. C intermediate scene:
       category == silent_intermediate   (even if owner_status marks the
       parent reel folder as REJECTED_BY_OWNER_VOICE_CHIP_ERA: a silent
       intermediate inside a pending-approval reel folder is still an
       intermediate scene, not a final candidate)
  4. A final candidate:
       owner_status == REJECTED_BY_OWNER_VOICE_CHIP_ERA
       (files in pending-approval/scheduling reel folders, Chip-voice era;
       after rule 3 these are category reel_or_experiment with audio)
  5. B complete directing experiment:
       any remaining experiment/reel category with technical.has_audio True
       (delivered_to_owner_copy, prototype_48h, and the audio-bearing
       records of reel_or_experiment / early_autonomous_experiment /
       gemini_loop_experiment / hundred_batch_legacy / popcorn_experiment /
       second_proof_batch / yasmin_method_experiment)
  6. C intermediate scene (fallback):
       any remaining record without audio (has_audio False) or with unknown
       audio (has_audio None): it cannot be shown to be a complete directing
       experiment, so it is treated as an intermediate scene/asset.

Notes:
  - Duplicates (duplicate_of_id not null, 59 records) keep the class of the
    canonical record they point to, even when their own owner_status differs
    (22 delivered_to_owner_copy duplicates sit in reel folders marked
    REJECTED_BY_OWNER_VOICE_CHIP_ERA while their canonical copy is
    NOT_APPROVED; they inherit B and are flagged is_duplicate).
  - Cultural duration target 30-40s is applied as a judgement only to
    classes A and B. For C/D/E duration bands are descriptive only.
  - All rates/medians are computed on unique (canonical) records to avoid
    double-counting duplicates; an all-records variant is kept in JSON.
  - Motion figures are technical proxies (core MAD), not audience behaviour.
    No retention or virality numbers are produced anywhere.
"""
import argparse
import collections
import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

CLASS_NAMES = {
    "A": "final_candidate",
    "B": "complete_directing_experiment",
    "C": "intermediate_scene",
    "D": "raw_material_visual_asset",
    "E": "synthetic_engineering_test",
}
CLASS_NAMES_AR = {
    "A": "فيديو نهائي مرشح",
    "B": "تجربة إخراج كاملة",
    "C": "مشهد وسيط",
    "D": "مادة خام / أصل بصري",
    "E": "اختبار هندسي اصطناعي",
}


def classify_canonical(rec):
    """Return (class_letter, rule_id) for a canonical (unique) record."""
    cat = rec.get("category")
    owner = rec.get("owner_status")
    has_audio = (rec.get("technical") or {}).get("has_audio")
    if cat == "third_party_stock_footage_not_our_reel":
        return "D", "D1_third_party_stock_category"
    if cat in ("test_or_preview", "voice_test"):
        return "E", "E1_test_or_voice_test_category"
    if cat == "silent_intermediate":
        return "C", "C1_silent_intermediate_category"
    if owner == "REJECTED_BY_OWNER_VOICE_CHIP_ERA":
        return "A", "A1_pending_approval_reel_folder_chip_era"
    if has_audio is True:
        return "B", "B1_experiment_with_audio_not_A"
    if has_audio is False:
        return "C", "C2_experiment_without_audio"
    return "C", "C3_audio_unknown_cannot_prove_complete"


def pct(num, den):
    return None if not den else round(100.0 * num / den, 2)


def median_or_none(values):
    vals = [v for v in values if isinstance(v, (int, float))]
    return round(statistics.median(vals), 4) if vals else None


def stats_for(records):
    """records: list of index records (already the chosen basis)."""
    tech = [(r.get("technical") or {}) for r in records]
    motion = [(r.get("motion") or {}) for r in records]
    durations = [t.get("duration_s") for t in tech if isinstance(t.get("duration_s"), (int, float))]
    fps_known = [t["fps"] for t in tech if isinstance(t.get("fps"), (int, float))]
    audio_known = [t["has_audio"] for t in tech if isinstance(t.get("has_audio"), bool)]
    motion_ok = [m for m in motion if "still_ratio_core" in m]
    gate_counts = collections.Counter(
        flag for r in records for flag in (r.get("gate_flags") or [])
    )
    n = len(records)
    return {
        "n": n,
        "duration_median_s": median_or_none(durations),
        "duration_known_n": len(durations),
        "pct_duration_below_25s": pct(sum(1 for d in durations if d < 25), len(durations)),
        "pct_duration_30_40s": pct(sum(1 for d in durations if 30 <= d <= 40), len(durations)),
        "pct_duration_above_58s": pct(sum(1 for d in durations if d > 58), len(durations)),
        "pct_1080x1920": pct(
            sum(1 for t in tech if (t.get("width"), t.get("height")) == (1080, 1920)), n
        ),
        "pct_30fps_tol_0p6": pct(sum(1 for f in fps_known if abs(f - 30) <= 0.6), len(fps_known)),
        "fps_known_n": len(fps_known),
        "pct_no_audio": pct(sum(1 for a in audio_known if a is False), len(audio_known)),
        "audio_known_n": len(audio_known),
        "audio_unknown_n": n - len(audio_known),
        "motion_measured_n": len(motion_ok),
        "motion_error_n": n - len(motion_ok),
        "pct_dead_hook_window_first_3s_of_motion_measured": pct(
            sum(1 for m in motion_ok if m.get("dead_hook_windows")), len(motion_ok)
        ),
        "still_ratio_core_median_proxy": median_or_none(
            [m.get("still_ratio_core") for m in motion_ok]
        ),
        "first_1s_core_mad_mean_median_proxy": median_or_none(
            [m.get("first_1s_core_mad_mean") for m in motion_ok]
        ),
        "first_3s_core_mad_mean_median_proxy": median_or_none(
            [m.get("first_3s_core_mad_mean") for m in motion_ok]
        ),
        "gate_flag_counts": dict(sorted(gate_counts.items())),
        "gate_flag_rates_pct_of_n": {
            k: pct(v, n) for k, v in sorted(gate_counts.items())
        },
    }


def group_stats(records, key_fn):
    groups = collections.defaultdict(list)
    for r in records:
        groups[key_fn(r)].append(r)
    out = {}
    for key in sorted(groups):
        all_recs = groups[key]
        unique_recs = [r for r in all_recs if not r.get("duplicate_of_id")]
        out[key] = {
            "count_all": len(all_recs),
            "count_unique": len(unique_recs),
            "count_duplicates": len(all_recs) - len(unique_recs),
            "stats_unique_basis": stats_for(unique_recs),
            "stats_all_basis": stats_for(all_recs),
        }
    return out


def fmt(v, suffix=""):
    return "—" if v is None else f"{v}{suffix}"


def stats_table_md(title, groups, label_fn):
    lines = [f"### {title}", ""]
    lines.append(
        "| المجموعة | الكل | الفريد | المكرر | وسيط المدة (ث) | <25ث % | 30–40ث % | >58ث % "
        "| 1080×1920 % | 30fps % | بلا صوت % | هوك ميت أول 3ث %* | وسيط still-ratio† "
        "| وسيط حركة أول 1ث† | وسيط حركة أول 3ث† |"
    )
    lines.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for key in groups:
        g = groups[key]
        s = g["stats_unique_basis"]
        lines.append(
            "| {label} | {ca} | {cu} | {cd} | {dur} | {p25} | {p3040} | {p58} | {pres} "
            "| {pfps} | {pnoaud} | {pdead} | {still} | {f1} | {f3} |".format(
                label=label_fn(key),
                ca=g["count_all"],
                cu=g["count_unique"],
                cd=g["count_duplicates"],
                dur=fmt(s["duration_median_s"]),
                p25=fmt(s["pct_duration_below_25s"]),
                p3040=fmt(s["pct_duration_30_40s"]),
                p58=fmt(s["pct_duration_above_58s"]),
                pres=fmt(s["pct_1080x1920"]),
                pfps=fmt(s["pct_30fps_tol_0p6"]),
                pnoaud=fmt(s["pct_no_audio"]),
                pdead=fmt(s["pct_dead_hook_window_first_3s_of_motion_measured"]),
                still=fmt(s["still_ratio_core_median_proxy"]),
                f1=fmt(s["first_1s_core_mad_mean_median_proxy"]),
                f3=fmt(s["first_3s_core_mad_mean_median_proxy"]),
            )
        )
    lines.append("")
    lines.append(
        "\\* مقام نسبة الهوك الميت هو السجلات المقاسة حركياً فقط (motion_measured_n في JSON)، "
        "لا كل الفريد. † مؤشرات حركة تقنية (core MAD) بديلة proxy، ليست سلوك جمهور ولا احتفاظاً."
    )
    lines.append("")
    return lines


def gate_table_md(groups, label_fn):
    flags = sorted(
        {f for g in groups.values() for f in g["stats_unique_basis"]["gate_flag_counts"]}
    )
    lines = ["### معدلات بوابات الخطأ حسب الفئة (أساس فريد، % من فريد الفئة)", ""]
    lines.append("| البوابة | " + " | ".join(label_fn(k) for k in groups) + " |")
    lines.append("|---|" + "---:|" * len(groups))
    for flag in flags:
        row = [f"`{flag}`"]
        for key in groups:
            s = groups[key]["stats_unique_basis"]
            cnt = s["gate_flag_counts"].get(flag, 0)
            rate = s["gate_flag_rates_pct_of_n"].get(flag, 0.0)
            row.append(f"{cnt} ({fmt(rate)}%)")
        lines.append("| " + " | ".join(row) + " |")
    lines.append("")
    return lines


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--index", default=str(ROOT / "REELS_INDEX.json"))
    ap.add_argument("--out-dir", default=str(ROOT / "analysis" / "revision"))
    args = ap.parse_args()

    index = json.loads(Path(args.index).read_text(encoding="utf-8"))
    records = index["records"]
    by_id = {r["video_id"]: r for r in records}

    # Classify canonical records first, then duplicates inherit.
    class_of = {}
    rule_of = {}
    for r in records:
        if not r.get("duplicate_of_id"):
            cls, rule = classify_canonical(r)
            class_of[r["video_id"]] = cls
            rule_of[r["video_id"]] = rule
    assignments = []
    for r in records:
        dup_of = r.get("duplicate_of_id")
        if dup_of:
            assert dup_of in class_of, f"duplicate target not canonical: {r['video_id']} -> {dup_of}"
            cls = class_of[dup_of]
            rule = f"inherit_from_{dup_of}"
        else:
            cls = class_of[r["video_id"]]
            rule = rule_of[r["video_id"]]
        r["_revision_class"] = cls
        assignments.append(
            {
                "video_id": r["video_id"],
                "revision_class": cls,
                "is_duplicate": bool(dup_of),
                "duplicate_of_id": dup_of,
                "category": r.get("category"),
                "owner_status": r.get("owner_status"),
                "rule": rule,
            }
        )

    # Verification: exactly one class each, totals 966 / 907.
    assert len(records) == 966, len(records)
    unique_records = [r for r in records if not r.get("duplicate_of_id")]
    assert len(unique_records) == 907, len(unique_records)
    assert len(assignments) == 966
    assert all(a["revision_class"] in CLASS_NAMES for a in assignments)
    class_groups = group_stats(records, lambda r: r["_revision_class"])
    assert sum(g["count_all"] for g in class_groups.values()) == 966
    assert sum(g["count_unique"] for g in class_groups.values()) == 907
    assert set(class_groups) == set(CLASS_NAMES), set(class_groups)
    category_groups = group_stats(records, lambda r: r["category"])
    assert sum(g["count_all"] for g in category_groups.values()) == 966
    assert sum(g["count_unique"] for g in category_groups.values()) == 907

    for cls in class_groups:
        class_groups[cls]["class_name_en"] = CLASS_NAMES[cls]
        class_groups[cls]["class_name_ar"] = CLASS_NAMES_AR[cls]
        class_groups[cls]["cultural_duration_target_30_40s_applies"] = cls in ("A", "B")

    result = {
        "account_id": "MUSE-04",
        "revision": "Astra CHANGES_REQUIRED 76/100 — class separation A-E",
        "source": "REELS_INDEX.json (966 records, snapshot in index file)",
        "totals": {
            "records_all": len(records),
            "records_unique": len(unique_records),
            "records_duplicates": len(records) - len(unique_records),
            "verified_class_sum_all": sum(g["count_all"] for g in class_groups.values()),
            "verified_class_sum_unique": sum(g["count_unique"] for g in class_groups.values()),
        },
        "mapping_rules_precedence": [
            "D: category == third_party_stock_footage_not_our_reel",
            "E: category in {test_or_preview, voice_test}",
            "C: category == silent_intermediate (even inside REJECTED pending-approval reel folders)",
            "A: owner_status == REJECTED_BY_OWNER_VOICE_CHIP_ERA (pending-approval/scheduling reel folders)",
            "B: remaining experiment/reel category with technical.has_audio == True",
            "C: remaining record with has_audio False or unknown",
            "Duplicates inherit the class of duplicate_of_id target and are flagged is_duplicate",
        ],
        "basis_note": (
            "Rates and medians use unique (canonical) records; stats_all_basis is also "
            "provided. Motion figures are core-MAD technical proxies, not audience "
            "behaviour. No retention/virality figures are computed or implied."
        ),
        "per_class": class_groups,
        "per_category": category_groups,
        "assignments": assignments,
    }

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "CLASS_STATS.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    # Arabic markdown report.
    md = []
    md.append("# إحصاءات الفئات A–E — مراجعة MUSE-04 بعد تقييم أسترا")
    md.append("")
    md.append(
        "المصدر: `REELS_INDEX.json` (966 سجلاً). كل سجل في فئة واحدة بالضبط. "
        "المجاميع المتحقق منها آلياً: الكل 966، الفريد (canonical) 907، المكرر 59. "
        "النسب والوسائط على أساس الفريد حتى لا تُحسب النسخ المكررة مرتين، "
        "ونسخة الأساس الكلي في `CLASS_STATS.json`."
    )
    md.append("")
    md.append("## قواعد التصنيف (بالأسبقية، أول قاعدة مطابقة تحسم)")
    md.append("")
    md.append("1. **D مادة خام/أصل بصري**: `category = third_party_stock_footage_not_our_reel`.")
    md.append("2. **E اختبار هندسي اصطناعي**: `category` في {`test_or_preview`, `voice_test`}.")
    md.append(
        "3. **C مشهد وسيط**: `category = silent_intermediate`، حتى لو كان داخل مجلد ريل "
        "بانتظار الاعتماد موسوماً `REJECTED_BY_OWNER_VOICE_CHIP_ERA`؛ الوسيط الصامت داخل "
        "مجلد ريل نهائي مرشح يبقى مشهداً وسيطاً لا نسخة نهائية."
    )
    md.append(
        "4. **A فيديو نهائي مرشح**: `owner_status = REJECTED_BY_OWNER_VOICE_CHIP_ERA` "
        "(ملفات مجلدات الريلزات بانتظار الاعتماد/الجدولة من حقبة صوت Chip، بعد استبعاد "
        "الوسائط الصامتة بالقاعدة 3؛ كلها `reel_or_experiment` وبصوت)."
    )
    md.append(
        "5. **B تجربة إخراج كاملة**: أي فئة تجربة/ريل متبقية مع `technical.has_audio = True` "
        "وليست A (تشمل `delivered_to_owner_copy` و`prototype_48h` والسجلات ذات الصوت من "
        "فئات التجارب)."
    )
    md.append(
        "6. **C مشهد وسيط (احتياط)**: أي سجل متبقٍ بلا صوت (`has_audio = False`) أو صوته "
        "غير معروف (`None`، سجل واحد)؛ لا دليل أنه تجربة إخراج كاملة."
    )
    md.append(
        "7. **المكررات ترث فئة الأصل**: السجلات الـ59 ذات `duplicate_of_id` تأخذ فئة السجل "
        "الأصلي وتُوسم `is_duplicate` في JSON، حتى عند اختلاف `owner_status` "
        "(22 نسخة `delivered_to_owner_copy` مكررة داخل مجلدات ريل موسومة بالرفض بينما "
        "أصلها `NOT_APPROVED`، فترث B)."
    )
    md.append("")
    md.append(
        "**هدف المدة الثقافي 30–40 ثانية يُطبق حكماً على A وB فقط.** مدد C وD وE وصفية "
        "فقط؛ بوابة «بلا صوت» مثلاً لا تعني فشلاً لأصل بصري صامت أو مشهد وسيط."
    )
    md.append("")
    md.append("## الإحصاءات حسب الفئة")
    md.append("")
    md.extend(
        stats_table_md(
            "جدول الفئات (أساس فريد للنسب والوسائط)",
            class_groups,
            lambda k: f"{k} — {CLASS_NAMES_AR[k]}",
        )
    )
    md.extend(gate_table_md(class_groups, lambda k: k))
    md.append("## الإحصاءات حسب الفئة الأصلية category")
    md.append("")
    md.extend(
        stats_table_md(
            "جدول الفئات الأصلية (أساس فريد للنسب والوسائط)",
            category_groups,
            lambda k: f"`{k}`",
        )
    )
    md.append("## قراءة دقيقة بلا اختراع")
    md.append("")
    a = class_groups["A"]["stats_unique_basis"]
    b = class_groups["B"]["stats_unique_basis"]
    md.append(
        f"- **A النهائية المرشحة**: {class_groups['A']['count_unique']} فريداً، وسيط مدتها "
        f"{a['duration_median_s']}ث، وداخل هدف 30–40ث {a['pct_duration_30_40s']}% فقط، "
        f"وتحت 25ث {a['pct_duration_below_25s']}%. هذه هي الفئة الوحيدة التي كانت "
        "بانتظار اعتماد المالك فعلاً، وكلها مرفوضة صوتاً (Chip) فليست جاهزة نشراً."
    )
    md.append(
        f"- **B تجارب الإخراج الكاملة**: {class_groups['B']['count_unique']} فريداً، وسيط "
        f"مدتها {b['duration_median_s']}ث، وداخل 30–40ث {b['pct_duration_30_40s']}%. "
        "تجارب كاملة بصوت لكنها ليست نسخاً نهائية مرشحة للاعتماد."
    )
    md.append(
        "- **C وD وE** لا تُحاكم ببوابات الريل النهائي: غياب الصوت أو قصر المدة فيها "
        "وصف لطبيعتها (وسيط/خام/اختبار) لا دليل فشل ريل. خلطها مع A وB كان سبب "
        "تضخيم أرقام مثل «516 بلا صوت» في التقرير الأول."
    )
    md.append(
        "- مؤشرات الحركة (still-ratio وحركة أول ثانية/ثلاث ثوانٍ والهوك الميت) قياسات "
        "بكسل تقنية proxy من محلل بأربعة إصدارات، وليست مشاهدة جمهور. "
        "**لا توجد هنا أي نسبة احتفاظ أو انتشار، ولا يجوز استنتاجها من هذه الأرقام.** "
        "الاحتفاظ الفعلي يبقى UNKNOWN حتى نشر معتمد وقياس جمهور حقيقي."
    )
    md.append(
        "- تعذر قياس الحركة جزئياً في سجلات `motion_error` (انظر `motion_error_n` لكل "
        "مجموعة في JSON)؛ نسب الهوك الميت مقامها المقاس حركياً فقط."
    )
    md.append("")
    (out_dir / "CLASS_STATS.md").write_text("\n".join(md), encoding="utf-8")

    print(f"records={len(records)} unique={len(unique_records)} duplicates={len(records)-len(unique_records)}")
    for cls in sorted(class_groups):
        g = class_groups[cls]
        s = g["stats_unique_basis"]
        print(
            f"{cls} {CLASS_NAMES[cls]}: all={g['count_all']} unique={g['count_unique']} "
            f"dup={g['count_duplicates']} dur_med={s['duration_median_s']} "
            f"<25%={s['pct_duration_below_25s']} 30-40%={s['pct_duration_30_40s']} "
            f">58%={s['pct_duration_above_58s']} 1080x1920%={s['pct_1080x1920']} "
            f"30fps%={s['pct_30fps_tol_0p6']} noaudio%={s['pct_no_audio']} "
            f"deadhook%={s['pct_dead_hook_window_first_3s_of_motion_measured']} "
            f"still_med={s['still_ratio_core_median_proxy']} "
            f"f1_med={s['first_1s_core_mad_mean_median_proxy']} "
            f"f3_med={s['first_3s_core_mad_mean_median_proxy']}"
        )
    print(f"wrote {out_dir/'CLASS_STATS.json'} and {out_dir/'CLASS_STATS.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
