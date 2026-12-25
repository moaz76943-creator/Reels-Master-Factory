# MASTER_BLUEPRINT — reels-master-factory (دستور نهائي، يعلو على كل ما قبله أسماء وأرقاماً)
أسماء reel_factory_v1 وreel_job.json ملغاة. المدخل job.json فقط، المخرج final_reel.mp4.
## هيكل
engine/reel_engine.py + engine/hud_renderer.py + engine/gate_check.py (8 شروط) + engine/voice_stage.py، assets/sfx_cc0/، assets/fonts/ Inter-Bold، bank/topics_ready.json، memory/LESSONS.md، queue/. إيقاف بوابات وأدوات جديدة؛ خمس أدوات فقط: Flow، rembg u2netp، HUD SVG+FFmpeg، Kokoro+faster-whisper، Foley CC0.
## ثوابت
TMPDIR ~/workspace/tmp، رندر واحد في الوقت نفسه.
محتوى Sev-0: إنجليزي فقط، صفر IPA/موسيقى/صوت نسائي/نساء/وجوه/أشخاص/أيدٍ/حيوانات/كائنات/أدوات حادة/فلك/تطور/نص محروق/اسم مالك.
صور Flow بكلفة 0، ماكرو خلفية داكنة، بطل ≥65%، ظل تماس، مرساة واحدة، وجملة النفي حرفياً في كل برومبت: no text, no watermark, no labels, no women, no people, no faces, no hands, no animals, no living creatures, no sharp blades, no cartoon, no pastel toy style.
حركة: rembg new_session("u2netp")، قناع fg/bg بـGaussianBlur radius=3، parallax fg scale 1.00->1.07 و+18px وbg -12px عند 30fps.
HUD: cairosvg 1080x1920 شفاف، عداد/Before-After/أسهم أزرق وبرتقالي-أحمر/عدسة، مربوط بقناع كل لقطة.
صوت: venv ~/workspace/venvs/kokoro، am_fenrir، سرعة 1.08-1.12 بلا atempo، صمت >0.16 يقص إلى 0.10-0.12، faster-whisper base.en int8 قبل الصور، WER>2% أو خطأ كلمة محورية = توقف وإعادة صياغة.
جهارة حرفية: acompressor=threshold=-20dB:ratio=3.5:attack=10:release=120:makeup=5dB,alimiter=limit=0.88:level=false,loudnorm=I=-14.0:TP=-1.5:LRA=6 ثم قياس ebur128: ‏-14±0.5 LUFS، قمة ≤-1، LRA 3.5-7.
Foley CC0 عند -20dB. كابشن ASS PlayRes 1080x1920، خط 86، Outline 6، Shadow 2، هوامش 90/220/580، صفر x>860 وصفر y>1380، 2-3 كلمات ≤15 حرفاً، كاراوكي ذهبي \kf، فجوة ≥40ms.
بنية: 27-29.5ث، 70-78 كلمة، 150-165 WPM، هوك 0-2.2، آلية، 11-13 لقطة كل 1.8-2.5ث، قطع صلب ضمن 60ms من نهاية كلمة، ذروة، لوب، ذيل صامت 0.20-0.30ث.
ترميز: libx264 high، yuv420p، b:v 3000k، faststart، aac 48k 160k، 1080x1920/30.
## gate_check — 8 شروط فقط
1 bitrate ≥2200k. 2 freezedetect>0.5 صفر وسواد صفر ولا لقطة>3.5ث. 3 صوت وذيل ضمن الحدود. 4 WER≤2% ومحورية 100%. 5 قطع بلا بتر ضمن 60ms. 6 كابشن ضمن الحواف والفجوة. 7 تنوع لقطات وسطية. 8 هوك مصغر 2.5ث بطل≥65% وورقة اتصال صفر عيوب معلنة.
## حكم
لا ريل ثانٍ قبل اعتماد GOLDEN_V1 فوق 80 صفر Sev-0 عند «الدخل المالي 3». Gemini نقد لا اعتماد. لا جدولة قبل اعتماد صريح، والجدولة APIs رسمية فقط.

## تعديل تقني إلزامي 2026-12-25 10:27 (يعلو على سرعة الصوت أعلاه)
Kokoro am_fenrir بسرعة 1.05 سريع جداً (219WPM بقياس ميوز1). المعتمد داخل المحرك: am_fenrir بسرعة 0.75 أو am_michael بسرعة 1.05، الأوضح بعد ASR، وتُقاس المدة والإيقاع بعد قص الصمت لا قبله. قبل faster-whisper يُحوَّل الصوت دائماً إلى 16kHz mono لأن 24kHz الخام يعطي توقيتات خاطئة.

## OWNER OVERRIDE 2026-12-25 22:15 Asia/Amman (يعلو على إيقافات الموافقة اليدوية وإيقاف الإنتاج الدوري؛ ثوابت هذا الدستور باقية)
- صفر انتظار بشري للإنتاج/الإصلاح. دورة إرسال كل 15 دقيقة بقفل Lease ذري SQLite (`~/workspace/ops/dispatch/lease_lock.py`) heartbeat وstale ‏45 دقيقة، بلا تداخل أو ازدواج.
- أولوية كل دورة: New Reel ثم Golden Template/Gate Fix ثم Deep Focus pending batch ثم Saleem AI task.
- Git محلي و`pull --rebase` قبل push إن وُجد remote؛ بوابات آلية: tests/syntax، ملف يدوي ≤400 سطر، لا dark ولا IPA/phonetics، ريل 85+ حتمي صفر عيوب، صفر موسيقى/وجوه/نساء/حيوانات/أصول غير مرخصة. نجاحها commit وpush مباشرة لفرع عمل Reels-Master-Factory بلا PR؛ ممنوع `release/play-store`.
- ريل 85+ صفر عيوب يدخل طابور APIs ‏12:00/20:00 Asia/Amman مباشرة بلا نشر فوري؛ عتبة 80 لا تكفي للطابور. «الدخل المالي 3» تحكيم ونقد لا تعطيل انتظار.
- فشل بوابة: محاولتا إصلاح ذاتي، ثم `blocked_tasks.log` بالخطأ الدقيق، revert للمكسور فقط عند الحاجة، فك القفل، ومسار صحي تالٍ؛ لا تجميد ولا انتظار.
- درجة حتمية /100: بوابة gate_check ‏8 شروط ×7.5=60، بنية (مدة27-29.5 و70-78 كلمة و150-165WPM وهوّك≤8 كلمات) 15، صور (≥10 فريدة وبطل≥65% وأسلوب ماكرو داكن) 15، محتوى نظيف وترخيص وفائدة يومية 10. الطابور يشترط ≥85 وصفر عيب مفتوح معاً.

## OWNER FINAL ORDER 2026-12-26 00:54 Asia/Amman (يعلو على كل ما قبله عند التعارض)
- محرك واحد رسمي وحيد: `engine/reel_engine.py`، وبوابته `engine/gate_check.py` ‏8/8 هي البوابة الرسمية الوحيدة؛ لا بوابات حاجبة جديدة.
- إنتاج مستمر كل 15 دقيقة بقفل Lease بلا تداخل، تحسين تدريجي، الهدف ≥85 وصفر Sev-0.
- كابشن 94px auto-fit نزولاً فقط عند الحاجة، عرض النص ≤860 (MarginL90 + عرض مجموعة ≤770)، خلفية شفافة تماماً بلا صندوق.
- لا اعتماد ذاتي: الدرجة الداخلية 85+ فحص أولي فقط لا اعتماد.
- كل 5 ريلزات ناجحة دفعة إلى Gemini على sali97m@gmail.com للاعتماد/الرفض، وتتحول إلى كل 10 عند الاستقرار؛ ميوز 4 يرسل وميوز 2 احتياط.
- اعتماد Gemini ‏≥85 وصفر عيوب شرط جدولة؛ «الدخل المالي 3» QA/تحكيم لا بديل عن اعتماد Gemini.
- تعديلات Gemini تُطبق في الدورة التالية ويُرد عليها بإثبات تطبيق لاعتماد جديد.
- جدولة فورية للمعتمد في خانتي 12:00/20:00 Asia/Amman على كل منصة جاهزة؛ APIs مفضلة، ودخول ذاتي بالمتصفح الثابت + قفل + بطاقة آمنة عند الحاجة، وCAPTCHA/2FA يُسجل للمنصة المتعثرة فقط ولا يوقف غيرها.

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
