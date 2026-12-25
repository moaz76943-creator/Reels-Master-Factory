# LESSONS
- الصور الممتازة لا تُهدر: أعد بناء المونتاج على نفس الصور (Gemini 65/100 GOLDEN_V1 السابق).
- كابشن لا يمتد عبر قطع أبداً؛ قطع عند حد جملة/شبه جملة ضمن 60ms.
- HUD ثابت الإحداثيات = قوس شبحي Sev-0؛ اربطه بقناع كل لقطة.
- أسهم التوصيل أفقية من الحساء نحو الزجاج؛ الموجات داخل/عبر الزجاج لا فوق الوعاء.
- MAD وحده يكفي خداعه؛ حركة داخلية مقاسة وحارس تجمد.
- سرعة صوت ثابتة بلا معايرة مدة/WPM تعارض مقاس؛ النص يُصمم بطول كلماته لبلوغ الثوابت معاً.
- سلسلة الجهارة الحرفية أعطت I=-15.2 مقاسة (قمة تمنع الرفع)؛ pre-gain 8dB + alimiter 0.5 قبل loudnorm يوصل I≈-14.2. LRA الصوت الموحد ~1.0-1.5 ولا يبلغ 3.5 بلا تشويه مقصود — تعارض مقاس يُعلن للمعتمد.
- LRA: سلسلة الضاغط سحقت LRA من 1.4 إلى 0.8. الحل المقاس 2026-12-25: قوس ديناميكية تحريري (هوك +2، آلية -6، تحذير +2.5، استيفاء سلس) + محدّد قمة مفرط العيّنة 192kHz (alimiter 0.82 attack1) بلا ضاغط/loudnorm: I=-14.1 TP=-1.6 LRA=3.8 وبوابة 8/8. alimiter بلا رفع عيّنة يتجاوز TP إلى +0.3.
- HUD float32 cache = 33MB×84 سبب OOM؛ uint8 إلزامي. كابشن auto-fit 86-104 بعرض ≤770px (الذهبي 94). حد بطل سفلي يُقاس hero_bbox في meta (الذهبي max=0.999 في 3 لقطات ماكرو مقصودة القص).
- بيئة الرندر: ~/workspace/venvs/kokoro (pillow/cairosvg/rembg ثُبّتت 2026-12-25)؛ --skip-voice يعيد استخدام voice.json.
- metal_ice_en 2026-12-25/26: ASR zero-duration word (Aluminum/continuously same start) overlapped captions -> engine merges caption groups with starts <0.25s apart, gap 0.05. LRA 3.4 -> arc dip -7.0/-4.5 gave LRA 4.0 I=-14.2. rembg hero_w is mask-salient not visual fill: full-frame puddle shot fg=0.046 hero=0.481; crop choice swings hero 0.51->0.999, hero-test crops before full render. Voice fit by syllable weight: 76 words am_michael 1.05 = 27.77s/164.2WPM WER0.
- balloon_water_en v2 2026-12-26: Flow 12 dark-macro (0 credits, sali97m) replaced bright set; s12 rembg hero<0.65 all crops -> dropped, s11 tight crop reused, unique11. Hero-test crops before render: s02 [0.15,0.1,1,0.95]=0.71, s08 [0.3,0.05,1,0.9]=0.999. Loudness I=-14.7 -> +0.8dB aresample192k alimiter0.88 => I=-14.0 TP=-1.0 LRA4.4 gate8/8 score100 queued 12:00.
- tomato_bag_en 2026-12-26: 76w am_michael1.05=28.01s/162.8WPM WER0 first try; Flow 12 dark-macro 0 credits sali97m, hero_w_min0.892 (s03 crop [0.05,0.2,1,0.85] fg0.145->0.245 hero0.892); gate8/8 I=-14.4 LRA4.3 preliminary100. OWNER FINAL ORDER 00:54: NOT queued, Gemini batch 4of5, Gemini>=85 zero-defect is scheduling condition.
- honey_crystal_en 2026-12-26: 77w am_michael1.05=29.68s>29.5, cut 3 words -> 74w 28.48s/155.9WPM WER0. Flow 12 dark-macro 0 credits sali97m project cab88e38; s06 hero0.621 crop[0.12,0.18,0.88,0.84]->0.816, hero_min0.696 (s05); gate8/8 I=-14.4 LRA4.2 font94 preliminary100, Gemini batch1 5of5 pending approval, NOT scheduled/published.

## OWNER MASTER ORDER 2026-12-26 01:36 Asia/Amman (يعلو على كل ما قبله عند التعارض)
- محرك واحد `engine/reel_engine.py` وبوابة `engine/gate_check.py` 8/8 فقط؛ إنتاج كل 15 دقيقة بقفل Lease بلا تداخل؛ الهدف اعتماد Gemini ≥85 وصفر Sev-0؛ مجاني ومرخّص فقط، Foley CC0 حقيقي فقط، صفر موسيقى.
- الصوت: Kokoro أو Pocket؛ استثناء وحيد edge Christopher لقناة Learn English فقط وبجمل ≥2.1ث؛ حظر tiny-voca وeSpeak وSupertonic. ممنوع عبارة "without music" في العنوان/الوصف.
- صفر Sev-0: نساء/وجوه/أشخاص/حيوانات/أدوات حادة/فلك/تطور/أسماء أشخاص/بروفايل. كابشن 94px auto-fit نزولاً فقط، عرض النص ≤860، خلفية شفافة تماماً بلا صندوق.
- دفعات Gemini كل 5 ريلزات ناجحة ثم 10 عند الاستقرار (sali97m@gmail.com Neon/أعلى مجاني)؛ تعديلات Gemini تُطبق في الدورة التالية ويُرد بإثبات تطبيق لاعتماد جديد؛ لا جدولة قبل اعتماد Gemini ≥85 صفر عيوب.
- 10 قنوات YouTube موثقة، Secrets في reels-auto-publisher، client مشترك (أسماء فقط، لا أسرار أبداً في أي ملف/محادثة): CH1 hikmakulyawm (عربي)، CH2 offscriptdailyfacts، CH3 deepfocus7547، CH4 learnenglishdaily-m4h (Learn English A2-B1)، CH5 offscriptfacts، CH6 hikmakulyawm1 (عربي)، CH7 curious.every.day.1، CH8 whyithappensclips، CH9 lamha.thakiya، CH10 smartglimpse.shorts. هذا يلغي "إنجليزية فقط" بقدر القناتين العربيتين وقناة Learn English فقط.
- ريل واحد لقناة YouTube واحدة فقط (لا تكرار عبر قنوات YouTube)؛ cross-post لمنصات مختلفة مسموح. GitHub Actions وحدها ترفع/تجدول؛ ممنوع رفع/جدولة مباشرة من أي وكيل.
- حجز الموضوع قبل الرندر بـ`target_channel` واحد فقط في job/metadata/bank/queue؛ `published_log` يسجل الموضوع + بصمة الملف (sha256) لمنع التكرار (dedup) قبل أي رندر/رفع.
- الأساسيات أولاً CH10/CH8/CH4/CH3 بخانتي 12:00 و20:00 Asia/Amman؛ الفائض للقنوات الست الباقية بفيديو فريد لكل قناة.
- المعتمد من Gemini يُجدول فوراً على كل منصة جاهزة؛ عائق منصة واحدة لا يوقف غيرها ويُسجل وحده.
- bread_freezer_en 2026-12-26: 73w am_michael1.05=28.50s/153.7WPM WER0 after rephrase toast->toaster (ASR toes, WER2.67%->0). Flow s01-s10 0 credits sali97m project 0221052d then usage limit (not charged); s11/s12 Meta Image fallback announced, same dark-macro gates. hero_w_min0.769 (s08 toaster), font94, gate8/8 I=-14.4 TP=-1.5 LRA4.4 preliminary100, Gemini batch2 1of5 pending, NOT scheduled/published.
