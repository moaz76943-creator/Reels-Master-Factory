# MUSE_INTEGRATION_GUIDE — كيف يستفيد كل حساب MUSE من التحسينات فوراً

## MUSE-01 (الهندسة والأتمتة والاختبارات)
- **البوابة الموحدة:** استخدم `src/quality/qa_gate.py` كبوابة Fail-Closed قبل أي عرض أو جدولة (يجمع `video_probe` المطوّر بـ `yuv420p/faststart` + `freeze_detect` بعتبة `0.5s` + `motion_audit` + `audio_qc` + `subtitle_check` + `script_validator` + `rights_gate`).
- **الجدولة:** استخدم `src/pipeline/scheduler.py` لتنفيذ أولوية «الأفضل أولاً» واستبعاد غير المتحقق من نطقه أو حقوقه آلياً.
- **الاستئناف:** `src/pipeline/build_reel.py --resume` يحفظ `state.json` ويمنع إعادة تنفيذ المراحل السليمة.
- **الاختبارات:** شغّل `python3 -m unittest discover -s tests -v` (يغطي الآن كل الأخطاء التاريخية في `REGRESSION_TESTS.md`).

## MUSE-02 (الأنيميشن والإنفوجرافيك والإخراج)
- **محرك الرسم الجديد:** استخدم `src/visual/engine_core.js` لبناء مشاهد 1080×1920 عمودية جديدة بإضاءة وظلال وجزيئات فيزيائية وقطرات ثلاثية الأبعاد، دون مخلفات `partial_movie_files` التي سببت 88% من تضخم أرشيف Manim.
- **بوابة الحركة المطورة:** `src/quality/motion_audit.py` يعمل بـ NumPy + Pillow + FFmpeg دون الحاجة لـ OpenCV، ويقيس:
  - `masked_static_ratio` (بعزل شريط الترجمة `y 65–84%`)
  - `frozen_behind_caption_ratio`
  - `zoom_only_suspect` (عبر phase correlation واختبار التحجيم المركزي)
  - `loop_match_mae` (للتحقق الرقمي من مطابقة إطار البداية والنهاية)
  - لوحة 12 إطاراً + لوحة `270px` لاختبار وضوح الهاتف الصغير.
- تحميل خط `CairoLocal` إجبارياً قبل الإطار 0 عبر `document.fonts.load('800 52px "CairoLocal"', ...)` في `src/visual/storyboard_runner.html` لمنع `font_loaded: false`.
- بوابة مقاومة التحايل (`hero_strong_px_mean`, `bg_strong_px_mean`, `hero_excess_px_mean`, `hero_static_ratio`, `max_hero_static_run_s`) التي تفشل أي فيديو يحرّك الخلفية/الجزيئات فقط فوق عنصر رئيسي ثابت.
- قالب `src/animation/manim_vertical_template.py` محفوظ كما هو للاستخدام الاختياري.

## MUSE-03 (الصوت العربي والنطق والمزامنة)
- **محرك الصوت القابل للتبديل:** `src/audio/voice_engine.py` يدعم 4 مسارات (`human_wav`, `silma_local`, `edge_tts_prototype`, `silent_master`)، ويقص الصمت جملة-بجملة مع إعادة معايرة توقيت `WordBoundary` لمنع أي انزلاق للترجمة.
- **قاموس الأخطاء:** `src/arabic/arabic_tts_lint.py --dictionary contributions/MUSE-03/ARABIC_ERROR_DICTIONARY.json` يفعّل تحذيرات `DICTIONARY_WATCH` على الكلمات التاريخية الحساسة، كما أُصلِح خطأ `DOUBLE_DIACRITIC` الذي كان يعترض على الشدة+الحركة الصحيحة، وأُضيفت قاعدة `SINGLE_LETTER_SPOKEN`.
- **الترجمة المستقلة:** `src/subtitles/rtl_karaoke_renderer.py` جاهز كمسار Pillow+`libraqm` رسمي مستقل عن `libass`.
- **المؤثرات:** `src/audio/sfx_synth.py` يولّد مؤثرات فيزيائية **غير موسيقية** 48kHz stereo خالية تماماً من الحقوق.
- **بوابة الحقوق:** `src/quality/rights_gate.py` يفصل الطبقات الست ويمنع نهائياً الأصوات المحظورة (`piper`, `tiny_voca`, `supertonic`, `taim`, `xtts`, `fasih_cpml`).

## MUSE-04 (الهوكات والسيناريو والاحتفاظ)
- **فاحص السيناريو:** ضع أي فكرة من بنك الـ100 هوك داخل صيغة `reels/<id>/reel_spec.json` (على غرار `reels/R0001_leidenfrost/reel_spec.json`) ثم شغّل `src/arabic/script_validator.py`.
- يتحقق آلياً من: فصل النصوص الثلاثة، كثافة التشكيل، تطابق الأرقام المرسومة/المنطوقة `1:1`، وجود مصدرين علميين على الأقل، 3 هوكات مقارنة و3 خيارات بصرية، كشف المصطلح بعد الظاهرة، والخطوط الحمراء للمالك.
- أثر الهوكات على الجمهور يبقى موسوم `HYPOTHESIS_UNTESTED` / `UNKNOWN` حتى تتوفر بيانات نشر حقيقية عند 48h/7d.

## متطلبات التشغيل المستقل لدى حسابات MUSE (CPU دون GPU — صفر حصة AI)
- **صفر اعتماد على حصة Antigravity:** بمجرد كتابة `reel_spec.json` يعمل مسار البناء والأنيميشن والمؤثرات والترجمة وQA بالكامل محلياً عبر Python + FFmpeg + Chromium دون استدعاء أي نموذج AI أو استهلاك حصة.
- **متطلبات العتاد (CPU-only):** معالج 4 أنوية فأكثر (لا حاجة لـ GPU للرندر أو المؤثرات أو QA)، ذاكرة `4GB RAM` على الأقل (`~2GB` فارغة)، مساحة قرص `~3GB` (للمستودع + Chromium + ملفات البناء المؤقتة). زمن الرندر المقاس لريل 35 ثانية بدقة `1080×1920@30fps` على CPU فقط: `~2–3.5` دقيقة. (وجود GPU اختياري فقط لتسريع نماذج TTS العصبية المحلية مثل `SILMA`.)
- **متطلبات البرمجيات:** Linux (Ubuntu 22.04/24.04) أو macOS أو WSL2، Python 3.10–3.12، `ffmpeg` 6+، متصفح Chrome/Chromium، تثبيت `pip install -r requirements-factory.txt` (يتضمن `numpy`، `Pillow` مع `libraqm`، `playwright`، `edge-tts`)، والخط المرخص `assets/fonts/Cairo-Variable.ttf` (SIL OFL 1.1) مدمج داخل المستودع.
- **أمر التشغيل المستقل (دون إنترنت في مسار الصوت البشري):**
  `python3 src/pipeline/build_reel.py reels/R0001_leidenfrost_v2 --output-dir /tmp/r0001_v2_out --backend human_wav --voice-wav /path/to/consented_male.wav --consent-id OWNER_CONSENT_01 --resume`
- **التحقق قبل أي تسليم:** `python3 -m unittest discover -s tests -v` ثم `python3 scripts/secret_scan.py .`.

## ترقيات المصنع في v2 (متاحة لكل حساب MUSE منفرداً)
- **تعدد المحركات المفصول عن المشهد (`src/visual/engines/`):** اختر المحرك لكل فيديو من `reel_spec.json` (`webgl_3d`، `canvas2d`، أو `blender_cli`) مع بصمة `SHA-256` للملفات الكاملة (`compute_content_digest()` دون اقتطاع أول 2000 حرف).
- **محرك WebGL2 Analytical 3D Raytracing (`src/visual/engines/webgl_3d.py` + `src/visual/webgl_runner.html`):** يعمل محلياً على CPU (`SwiftShader`) بسرعة `~2.1–2.3 fps` عند `scale=0.50` (`540×960` ثلاثي الأبعاد + طبقة خط `CairoLocal` أصلية `1080×1920`) مع دعم `cues_karaoke.json` (`start`/`end` و`words: [{text, start, end}]`).
  - اختبار لقطات سريع قبل أي رندر كامل: `python3 src/visual/engines/webgl_3d.py --variant full_v2 --scale 0.50 --timing /tmp/out/timing_plan.json --cues /tmp/out/cues_karaoke.json --stills 0.0,1.8,10.0 -o /tmp/stills --json`
- **مكافحة تكرار القوالب (`src/pipeline/style_registry.py` + `registry/style_catalog.json`):** يفحص تنوع 16 أسلوباً بصرياً قبل الإنتاج:
  `python3 src/pipeline/style_registry.py reels/<id>/reel_spec.json` (استخدم `--record` بعد اعتماد النسخة).
- **الناقد الإبداعي الحتمي (`src/quality/creative_critic.py`):** يقيس جمود الافتتاحية، أطول ثبات تكوين، ازدحام الصناديق (`ui_clutter_score`)، شبحية الانتقالات، تباين الهاتف، وحركة أول `1.5s` مع مقارنة A/B بالنسخة السابقة:
  `python3 src/quality/creative_critic.py NEW.mp4 --compare-prev PREV.mp4 --md-out critic.md`
- **الاستفادة الانتقائية من `Saleem-AI-Capabilities-Hub`:** راجع `https://github.com/moaz76943-creator/Saleem-AI-Capabilities-Hub` عبر `scripts/search_capabilities.py --domain reels` عند ظهور حاجة حقيقية فقط؛ لا تعتمد أي مهارة أو أداة تلقائياً قبل فحص الترخيص والتجربة المحلية (مثلاً أداة `agent-handoff-resume` ممتازة لفحص `RESUME.md`، بينما `libass` غير مناسب للكاراوكي العربي مقارنة بـ Pillow+`libraqm`). لا ترفع أي بيانات خاصة إلى المكتبة العامة.
