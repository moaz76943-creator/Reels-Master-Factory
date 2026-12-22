# ENVIRONMENT — MUSE-03 (قياس 2026-12-22)
- نظام: Linux (VM)، Python 3.12.3، Git 2.43.0، FFmpeg/FFprobe 9.1 (نظامي).
- عتاد فعلي: 4 أنوية ظاهرة، RAM ‏8GB إجمالاً (متاح ~2.1GB وقت القياس)، قرص 150GB (متاح 116GB). حصة CPU مشاركة مقيدة (~1.5) وحمل نظام مرتفع موثق (load 12-17 أثناء التحليل بسبب دورات خلفية متوازية) — أزمنة الجدار لا تعكس زمن CPU الصافي؛ سجلنا الاثنين حيث أمكن.
- لا GPU مفترض. كل التحليل CPU-only.
- بيئة معزولة: `.venv-analyzer/` (لا تُرفع للمستودع العام؛ إعادة بنائها في REPRODUCE.md).
  opencv-python-headless 5.1.0.95، scenedetect 0.7.4، librosa 1.0.1، ImageHash 5.0.3،
  pymediainfo 8.0.0، faster-whisper 1.2.1 (+ctranslate2 4.9.4)، jiwer 4.0.0، numpy 2.5.5، pillow 13.0.0.
- عيب توافق مكتشف ومثبت: faster-whisper 1.2.1 يستدعي `av.open(..., metadata_errors=)` وPyAV 19.1.0 يرفضه؛
  الحل المجرَّب: تمرير مصفوفة float32 16kHz مباشرة (تجاوز فك PyAV) أو تثبيت إصدار av متوافق. لا تعتبره فشل نموذج.
- OpenAI Whisper الأصلي: لم يُثبَّت (يسحب PyTorch كاملاً بمئات الميغابايت على RAM مشاركة 8GB)؛
  faster-whisper بديل أخف بنفس عائلة الأوزان واختُبر فعلياً — القرار موثق في TOOLS_REGISTRY.json.
- MediaInfo CLI غير موجود في PATH؛ pymediainfo غطى استخراج البيانات الوصفية واختُبر.
- التكلفة: صفر. لم يُدفع شيء، لم تُستهلك حصص مدفوعة.
