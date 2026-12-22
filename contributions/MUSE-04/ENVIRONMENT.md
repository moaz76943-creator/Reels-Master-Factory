# ENVIRONMENT — MUSE-04 (مقاس 2026-12-22 Asia/Amman)
- الجهاز: Linux VM، 4 أنوية ظاهرة، حصة CPU مشتركة 1.5، ذاكرة 7.8GiB (المتاح لحظة الفحص نحو 0.58GiB بسبب وكلاء موازين)، بلا GPU، قرص workspace ‏150GB (مستعمل 97GB)، /tmp ‏512MB فقط — الخدش الكبير في workspace لا /tmp.
- Python 3.12.3، FFmpeg/FFprobe 9.1، git، rg 14.1.0، fd 9.0.0.
- بيئة أدوات معزولة أنشئت لهذه المهمة: contributions/.venv-muse04-tools (--system-site-packages لإعادة استعمال numpy 1.26.4/Pillow 10.2.0/SciPy 1.11.4 من النظام).
- مثبت ومختبر فيها اليوم: opencv-python-headless 5.1.0.95، scenedetect 0.7.4، ImageHash 5.0.3، pymediainfo 8.0.0، librosa 1.0.1 (+numba/soundfile/soxr). الأدلة: benchmarks/tool_tests_rice01.json.
- موجود أصلاً قبل المهمة ومختبر سابقاً: faster-whisper 1.2.1 + ctranslate2 + sherpa-onnx 2.0.4 + نموذج whisper-base int8 محلي (433MB) في root-fix-2026-12-21/venv-timing؛ rembg 2.0.93 في venv-rembg (بلا أوزان قصّ منزّلة عند آخر فحص موثق)؛ pymunk 7.4.0 في venv-timing.
- Whisper الأصلي (openai/whisper): لم يُثبّت — يعتمد PyTorch (تنزيل بعدة GB وذاكرة تشغيل لا تناسب 0.58GiB المتاحة)، والبديل الأخف faster-whisper/sherpa موجود ومختبر. الحالة: INCOMPATIBLE لهذه البيئة، لا FAILED تجربة.
- MediaInfo الثنائي: غير موجود على PATH؛ pymediainfo 8.0.0 (يحمل libmediainfo) مثبت ومختبر بديلاً.
- توليد فيديو Meta: محجوب إقليمياً 403 video_not_available لهذا الحساب (أعيد اختباره 2026-12-20، صفر يومياً) — قيد دائم موثق، لا عطل مؤقت.
- الصور من Meta Image 2، والصوت المفضل كان Meta/Chip ثم رفضه المالك سمعياً 2026-12-21 (لكنة أجنبية)؛ لا صوت معتمد حتى تاريخ الحقيبة.
