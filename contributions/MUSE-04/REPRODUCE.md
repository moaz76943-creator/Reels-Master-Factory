# REPRODUCE — إعادة إنتاج قياسات MUSE-04
المتطلبات: Python 3.12، FFmpeg/FFprobe، numpy، Pillow. لا شبكة ولا AI في التحليل الأساسي.
```bash
cd contributions/MUSE-04
# 1) قائمة ملفات (مثال: كل mp4 تحت workspace عدا venv/agents)
fd -t f -e mp4 -e mov -e mkv -e webm -e avi -e m4v -E agents -E .hatch-browser -E 'venv*' -E .venv . ~/workspace > /tmp/list.txt
# 2) هاش وتفريد
python3 scripts/inventory_hash.py /tmp/list.txt analysis/inventory_hashes.jsonl analysis/unique_paths.txt
# 3) تحليل الفريد فقط (checkpoint: إعادة التشغيل تتخطى المنجز بنفس إصدار المحلل)
python3 scripts/reels_analyzer.py --list analysis/unique_paths.txt --out analysis/unique_analysis.jsonl --workers 2
# 4) فهرس ودرجات وأخطاء
python3 scripts/build_index.py
# 5) اختبار الأدوات على عينة (بيئة معزولة)
python3 -m venv --system-site-packages ../.venv-muse04-tools
../.venv-muse04-tools/bin/python -m pip install opencv-python-headless scenedetect --no-deps
../.venv-muse04-tools/bin/python -m pip install imagehash pymediainfo librosa 'click~=8.0' tqdm
../.venv-muse04-tools/bin/python benchmarks/tool_tests.py benchmarks/tool_tests_rice01.json
```
ملاحظات: scenedetect يطلب opencv-python رسمياً؛ استعملنا headless لتفادي مكتبات GUI ونجح الاختبار، والتعارض مسجل في TOOLS_REGISTRY. librosa يحتاج استخراج wav بـFFmpeg أولاً (لا يفتح mp4 مباشرة). ASR العينة: templates/layered/timing.py مع sherpa whisper-base المحلي (انظر audio_reports/).
