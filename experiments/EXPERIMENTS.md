# EXPERIMENTS — سجل التجارب الموثقة

قاعدة: أداة تقنية جديدة واحدة في نافذة التجربة، على فيديو واحد، اعتماد بدليل رقمي وموافقة Saleem. تجربة بلا قياس ليست تجربة.

## EXP-001 — PySceneDetect 0.7.4 لكشف إيقاع المشاهد (2026-12-21)
- **الفرضية:** كشف آلي للقطات الطويلة/الجامدة يصلح علم بوابة إيقاع.
- **الإعداد:** scenedetect 0.7.4 (BSD-3-Clause) + opencv، CPU فقط؛ علم للقطات >4.5s.
- **العينة:** balloon ‏44.5s. **النتائج:** ContentDetector الافتراضي 10 مشاهد أطولها 12.38s و3 أعلام؛ AdaptiveDetector ‏15 مشهداً أطولها 7.42s (27.22–34.64) ولقطة 4.96s وبقية الخانات 2.46–2.50s. الكلفة ~20.1s ±1.7s لكل فيديو بقياس hyperfine.
- **القرار:** AdaptiveDetector؛ حالة EXPERIMENT لا بوابة صلبة؛ التالي تحقق على فيديو معروف الجمود ثم قرار مالك.

## EXP-002 — أصوات عربية (2026-12-16 إلى 18)
- **العينات:** Piper ‏2/10 مرفوض؛ Tiny Voca محظور؛ Supertonic3 M1 أخطاء موثقة مرفوض؛ Taim ‏+10% نطق خاطئ مرفوض؛ Charon ‏84/100 مقبول بحصة ~10/يوم؛ Hamed فصحى مبسطة معدل طبيعي مقبول بشرياً.
- **القرار:** Hamed أسلوب معتمد نطقاً؛ حقوق الجميع التجارية غير مثبتة.

## EXP-003 — ترجمة كاراوكي عربية (2026-12-19)
- **المقارنة:** libass فشل BiDi؛ Pillow+libraqm PNG نجح RTL.
- **القرار:** Pillow+libraqm معتمد، libass ممنوع للكاراوكي العربي.

## EXP-004 — أساليب بصرية صامتة (2026-12-16)
- **النتائج:** دفع كاميرا على أصل مولد 63؛ SVG ‏49؛ رسم جزيئي حركي 45؛ بوابة 85 لم تُجتز.
- **القرار:** لا أسلوب رئيسي منها؛ Manim تخطيطي هو المسار الحالي.

## EXP-005 — نشر وقياس جمهور (2026-12-19 إلى 21)
- **الإعداد:** فيديوهات مجدولة بموافقة مالك، قياس مبكر و48h/7d مخطط.
- **النتائج:** مشاهدات 11/8/5/3 و2/0، تفاعل صفر، متوسط مشاهدة عينة 8s.
- **القرار:** الدرجات لا تكفي؛ تجربة محتوى منظمة 14 فيديو بمتغيرات معزولة وقياس احتفاظ.

## مؤجل صراحة (لا يُفتح بلا قرار)
Pedalboard، DeepFilterNet، pyvips، resvg، Glaxnimate — واحدة تلو الأخرى عند حاجة سجل أخطاء. نماذج ثقيلة محلية مؤجلة لقيود CPU/RAM. أي أداة جدولة لا تؤخر تجربة المحتوى.


## EXP-STUDIO-01 — independent CPU previews, 2026-12-22
Two private 30 s previews, each 900 frames at 1080×1920. Orbit and race both passed the project freeze check at -60 dB / 0.5 s. Race initially flagged four intervals before camera changes. At -50 dB the final orbit still reports low change at 4.2, 6, 8.33 and 9.23 s and race at 25 s. Integrated loudness / decoded true peak were -14.1 LUFS / -1.3 dBTP and -14.0 / -1.6 respectively. Five local unit tests passed. No narration, owner approval or audience evidence. Trial only.

## EXP-STUDIO-02 — earlier evidence and motion traces
Compared 16 frames at 30 fps starting at 4.2, 6, 8.33 and 9.23 seconds for orbit and 25 seconds for race. Maximum mean absolute RGB difference from the first frame in rows 400–1309 increased at each sample. Equal-time outlines show reversal on a diameter. A restrained finish zoom keeps the speed comparison visible. Seven local studio tests including loop continuity. Sampled frames only, no narration or retention result.

## EXP-STUDIO-03 — encoded motion and track alignment
Two local 30 s orbit renders, 1080×1920 at 30 fps. FFmpeg freezedetect at -50 dB for 0.5 s reported seven starts before and zero after emphasis changes. The final export had 900 frames, aligned AAC and video at 0–30 s, -14.1 LUFS and -1.0 dBTP. Effects only. No narrator, audience measurement or release approval. Moved the diameter cue to 1.95 s. Checked built-in caption characters against Noto Kufi Arabic Bold. Reject silent or truncated PCM takes before effects and mismatched reused pictures. Nine local studio tests passed.

## DOT-04 — 2027-01-01

Validated a local subset of 8 bootstrap and 17 studio tests, GiveMotion inventory 136/136 and both private fixture archive hashes. Missing runtime stopped the local probe before rendering. No release or publication approval.\n\n## DOT-05 — clean CPU replay (2027-01-01)

Two exact silent references and one 766-frame full visual replay matched the originals. Re-synthesis changed waveform bytes. The independent local AAC check matched all 83 words within 180 ms after measured window alignment. No publishing or automatic approval.\n

## DOT-06 — scene atlas and motion trials (2027-01-01)

C019 passed 14 local tests and three 90-frame silent studies. A separate 068 replay passed the receipt check. Spoken C019 and full editing remain pending. No release.
