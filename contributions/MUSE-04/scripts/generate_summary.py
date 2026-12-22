#!/usr/bin/env python3
"""SUMMARY.md from SUMMARY_STATS.json + SAMPLE.json (no hand-typed numbers)."""
import json
from pathlib import Path
B = Path(__file__).resolve().parent.parent
s = json.loads((B / "analysis/SUMMARY_STATS.json").read_text(encoding="utf-8"))
sample = json.loads((B / "analysis/SAMPLE.json").read_text(encoding="utf-8")) \
    if (B / "analysis/SAMPLE.json").exists() else []
def top(d, n=20):
    return "\n".join(f"- {k}: {v}" for k, v in list(d.items())[:n])
txt = f"""# SUMMARY — MUSE-04 (هوكات/احتفاظ/سيناريو + تحليل كامل)
لقطة جرد 2026-12-22 Asia/Amman من مساحة هذا الحساب فقط. الإنتاج الموازي قد يضيف ملفات بعد اللقطة.

## الحكم أولاً
لا ريل معتمداً ولا منشوراً، ولا صوت ولا أسلوب بصري معتمداً. أكبر هدر: إنتاج العدد قبل حسم الصوت والموضوع والأسلوب. القياسات أدناه تشخّص، ولا تمنح جودة؛ حكم المالك في OWNER_FEEDBACK يلغي الدرجات.

## الجرد
- ملفات فيديو مكتشفة: {s['total_files']} ({s['total_bytes']/1e9:.2f} GB)
- فريدة بالهاش sha256: {s['unique_sha256']}، نسخ متطابقة: {s['duplicates']}، مجموعات ريل/إصدارات: {s['reel_groups']}
- حُللت تقنياً (فريد): {s['analyzed_unique']}، فشل كلي: {s['failed_unique']}، أخطاء حركة جزئية (timeout/decoded=0): {sum(s.get('motion_error_unique',{}).values())}، إصدارات محلل: {s.get('analyzer_versions_unique')}
- زمن تحليل آلي مجموع (ثوانٍ عمل): {s['analysis_seconds_total_unique']}
- عينة ذكية للمراجعة العميقة: {len(sample)} (contact sheets في contact_sheets/، القائمة analysis/SAMPLE.json)

## التصنيف (كل الملفات)
{top(s['by_category'])}

## بوابات الخطأ على الفريد فقط
{top(s['gate_flags_unique'])}

## تصنيف القياس على الفريد (ليس حكم جودة)
{top(s['classification_unique'])}

## المدة والحركة
- كل الفريد: وسيط مدة {s['all_unique']['duration_median_s']}ث، تحت 25ث: {s['all_unique']['duration_lt25']}، في 30-40ث: {s['all_unique']['duration_30_40']}، وسيط still-ratio: {s['all_unique']['still_ratio_median']}
- ريلزاتنا بلا stock: وسيط مدة {s['our_reels_unique_excl_stock']['duration_median_s']}ث، تحت 25ث: {s['our_reels_unique_excl_stock']['duration_lt25']}، في 30-40ث: {s['our_reels_unique_excl_stock']['duration_30_40']}، وسيط still-ratio: {s['our_reels_unique_excl_stock']['still_ratio_median']}
- بانتظار الاعتماد (نسخ scheduling): وسيط مدة {s['pending_approval_unique']['duration_median_s']}ث، تحت 25ث: {s['pending_approval_unique']['duration_lt25']}/{s['pending_approval_unique']['count']}، في 30-40ث: {s['pending_approval_unique']['duration_30_40']}

## حدود القياس (UNKNOWN لا نجاح)
- لا بيانات نشر/احتفاظ/انتشار؛ فرضيات الهوك غير مختبرة جماهيرياً.
- النطق/التشكيل/اللكنة: UNKNOWN بلا سماع بشري؛ ASR عينة فقط (audio_reports/).
- حركة كاميرا مقابل عناصر، نص الشاشة، الفيزياء، العلم، الحقوق: UNKNOWN آلياً في QUALITY_SCORES.csv.
- stock footage طرف ثالث ليس إنتاجنا وحقوقه غير مدققة هنا؛ لا يُرفع علناً.
- measured_band_mean متوسط بنود مقاسة فقط (وكلها proxy)، وتصنيف OWNER_REJECTED يعلو عليه.
"""
(B / "SUMMARY.md").write_text(txt, encoding="utf-8")
print("SUMMARY.md written")
