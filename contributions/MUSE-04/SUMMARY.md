# SUMMARY — MUSE-04 (هوكات/احتفاظ/سيناريو + تحليل كامل)
لقطة جرد 2026-12-22 Asia/Amman من مساحة هذا الحساب فقط. الإنتاج الموازي قد يضيف ملفات بعد اللقطة.

## الحكم أولاً
لا ريل معتمداً ولا منشوراً، ولا صوت ولا أسلوب بصري معتمداً. أكبر هدر: إنتاج العدد قبل حسم الصوت والموضوع والأسلوب. القياسات أدناه تشخّص، ولا تمنح جودة؛ حكم المالك في OWNER_FEEDBACK يلغي الدرجات.

## الجرد
- ملفات فيديو مكتشفة: 966 (20.51 GB)
- فريدة بالهاش sha256: 907، نسخ متطابقة: 59، مجموعات ريل/إصدارات: 720
- حُللت تقنياً (فريد): 907، فشل كلي: 0، أخطاء حركة جزئية (timeout/decoded=0): 15، إصدارات محلل: {'1.3.0': 500, '1.2.0': 230, '1.5.0': 173, '1.4.0': 4}
- زمن تحليل آلي مجموع (ثوانٍ عمل): 15229.1
- عينة ذكية للمراجعة العميقة: 37 (contact sheets في contact_sheets/، القائمة analysis/SAMPLE.json)

## التصنيف (كل الملفات)
- reel_or_experiment: 147
- silent_intermediate: 153
- gemini_loop_experiment: 31
- test_or_preview: 12
- third_party_stock_footage_not_our_reel: 78
- early_autonomous_experiment: 100
- popcorn_experiment: 126
- second_proof_batch: 56
- hundred_batch_legacy: 133
- yasmin_method_experiment: 28
- voice_test: 8
- prototype_48h: 1
- delivered_to_owner_copy: 93

## بوابات الخطأ على الفريد فقط
- duration_below_cultural_min_25s: 579
- not_1080x1920: 554
- no_audio_stream: 516
- dead_hook_window_first_3s: 147
- not_30fps: 100
- slideshow_risk_still_ratio_ge_0.5: 40
- still_gap_ge_3s: 32
- av_duration_diff_gt_0.05s: 6
- head_silence_ge_0.5s: 27
- audio_clipping_risk: 20
- duration_above_58s: 33
- black_frames_gt_2pct: 8

## تصنيف القياس على الفريد (ليس حكم جودة)
- OWNER_REJECTED: 128
- REJECT_REBUILD_measured<70: 241
- NEEDS_TREATMENT_measured70_80: 386
- MEASURED_CANDIDATE_ONLY_human_gate_still_required: 152

## المدة والحركة
- كل الفريد: وسيط مدة 17.89ث، تحت 25ث: 579، في 30-40ث: 31، وسيط still-ratio: 0.0
- ريلزاتنا بلا stock: وسيط مدة 17.36ث، تحت 25ث: 554، في 30-40ث: 17، وسيط still-ratio: 0.0
- بانتظار الاعتماد (نسخ scheduling): وسيط مدة 17.85ث، تحت 25ث: 117/128، في 30-40ث: 0

## حدود القياس (UNKNOWN لا نجاح)
- لا بيانات نشر/احتفاظ/انتشار؛ فرضيات الهوك غير مختبرة جماهيرياً.
- النطق/التشكيل/اللكنة: UNKNOWN بلا سماع بشري؛ ASR عينة فقط (audio_reports/).
- حركة كاميرا مقابل عناصر، نص الشاشة، الفيزياء، العلم، الحقوق: UNKNOWN آلياً في QUALITY_SCORES.csv.
- stock footage طرف ثالث ليس إنتاجنا وحقوقه غير مدققة هنا؛ لا يُرفع علناً.
- measured_band_mean متوسط بنود مقاسة فقط (وكلها proxy)، وتصنيف OWNER_REJECTED يعلو عليه.
