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

## EXP-006 — محرك Canvas2D/3D + نموذج R0001 تأثير لايدنفروست (2026-12-22)
- **الفرضية:** محرك HTML5 Canvas2D/3D (Playwright + Chromium -> FFmpeg `image2pipe mjpeg`) يزيل مخلفات Manim الجزئية، ويمنح إضاءة/ظلال/فيزياء وتشكيل عربي RTL سليماً، ويعمل محلياً بلا حصة نموذج.
- **الإعداد:** Ubuntu 24.04، 4 vCPU، 15GiB RAM، FFmpeg 6.1.1، Playwright 1.65.2 + Chrome، NumPy 2.5.5، Pillow 13.0.0 (`libraqm` مفعل)، `edge-tts 7.4.2` (`boundary="WordBoundary"` — تجريبي غير تجاري فقط).
- **نتائج الأداء (تحسين 15×):** نقل `rawvideo` RGBA (8.1MB/إطار) كان `0.8 fps`؛ التحويل إلى `canvas.toBlob('image/jpeg', 0.96)` (234KB/إطار) رفع السرعة إلى `9.17–11.9 fps` (~`115.3s` لرندر `1058` إطاراً لريل `35.23s`).
- **نتائج الصوت والإيقاع (`R0001_v3`):** `ar-SA-HamedNeural` (`rate="+8%"`) أعطى `119.1 WPM` بعد ضغط فجوات الصمت الداخلية (`>0.18s -> 0.12s` مع خريطة زمنية متقطعة لـ `WordBoundary`)، ما أزال `7` فجوات طويلة إلى `0`! `edge_word_count == subtitle_word_count` 1:1 على جميع المشاهد الخمسة (24/14/14/12/6).
- **نتائج QA الحتمية (`R0001_v3`):**
  - `video_probe`: PASS (`1080x1920`, `30.0fps`, `h264/yuv420p/aac`, `35.232s`, `faststart=True`)
  - `freeze_detect` (`>=0.5s`): PASS (`0` مقاطع)
  - `motion_audit`: PASS (`masked_static_ratio=0.0`, `frozen_behind_caption=0.0`, `zoom_only_suspect=False`, `loop_match_mae=7.64`)
  - `audio_qc`: PASS (`-14.19 LUFS`, `peak=-1.4 dB`, `lead=0.104s`, `tail=0.199s`, `long_gaps=0`)
  - `subtitle_check`: PASS (`24` عبارة) + Pillow+`libraqm` منفصل: PASS (`24` PNG + `cues.srt`)
  - `script_validator`: PASS (`5` مشاهد، `70` كلمة، `0` خطوط حمراء، `0` أخطاء `arabic_tts_lint`)
  - `rights_gate`: `prototype=PASS`، **`publish=BLOCKED`** (صوت `edge-tts` غير مثبت تجارياً + انتظار سماع المالك)
- **نتيجة فحص الحقوق الصوتية (2026-12):** `edge-tts` وAzure F0 لا يمنحان حقاً تجارياً صريحاً في شروط Microsoft Product Terms (محصور في Paid S0)؛ `Fasih-TTS-V1` و`XTTS` رخصة CPML غير تجارية؛ `kani-tts-400m-ar` يجمع `lfm1.0` ومجموعات غير محسومة؛ أفضل مسار مجاني تجارياً هو تسجيل بشري بإذن كتابي أو `SILMA TTS v1` (MIT كود / Apache-2.0 أوزان) بمرجع رجالي مملوك `<8s` (دون المرجع المدمج).
- **العيوب المتبقية بأمانة:** (1) `font_loaded` سجّل `false` برمجياً قبل أول رسم رغم وضوح الخط العربي بصرياً؛ (2) `scene_pacing` سجل `1 cuts` لأن الانتقالات تداخلية ناعمة بلا قطع جاف؛ (3) حقوق الصوت التجاري غير محسومة؛ (4) سماع المالك والجمهور: `REQUIRED_OWNER_SALEEM` / `UNKNOWN`.

## مؤجل صراحة (لا يُفتح بلا قرار)
Pedalboard، DeepFilterNet، pyvips، resvg، Glaxnimate — واحدة تلو الأخرى عند حاجة سجل أخطاء. نماذج ثقيلة محلية مؤجلة لقيود CPU/RAM. أي أداة جدولة لا تؤخر تجربة المحتوى.


## Resume integrity check
Run tests/test_resume_inputs.py through unittest discovery. Fixtures cover changed file tails, same-path replacement, modified sidecars and missing outputs. This checks cache integrity only, not production readiness.
