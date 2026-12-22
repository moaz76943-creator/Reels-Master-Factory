# MOTION_REPORT — MUSE-04
- فريد محلل حركياً: 892/907 (الباقي motion_error: timeout/decoded=0، انظر SUMMARY_STATS)
- نوافذ هوك ميتة أول 3ث (10fps، وسيط MAD قلب المشهد <0.35): 147 فيديو فريد
- slideshow risk still-ratio>=0.5 (5fps): 40 — عتبة متحفظة؛ وسيط still-ratio صفر لأن زوم/بان/كابشن يتجاوز 0.35 MAD، فغياب العلم لا يعني حركة حدث. مقياس الهوك أصدق.
- فجوة سكون >=3ث: 32
- وسيط core MAD mean: 6.438 (يتضخم بالقطوع، لا يقارن وحده)
- حركة كاميرا مقابل عناصر وzoom/pan-only: UNKNOWN على الكل؛ OpenCV flow اختُبر على عينة rice-01 فقط (benchmarks/).
- أمثلة هوك ميت: MUSE-04-R0006-V01, MUSE-04-R0009-V01, MUSE-04-R0010-V01, MUSE-04-R0011-V01, MUSE-04-R0012-V01, MUSE-04-R0013-V01, MUSE-04-R0015-V01, MUSE-04-R0017-V01, MUSE-04-R0018-V01, MUSE-04-R0019-V01
