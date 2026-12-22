# RUNBOOK_AND_RECOVERY — التشغيل المستقل والاستعادة (بلا اعتماد على حصة ذكاء اصطناعي)

كل ما في هذا الدليل يعمل **محلياً 100%** بأدوات مجانية ومفتوحة المصدر، ويستمر حتى بعد انتهاء أي حصة نموذج.

## 1) التثبيت النظيف (مرة واحدة)

```bash
sudo apt-get update && sudo apt-get install -y ffmpeg fonts-noto-core
python3 -m pip install -r requirements-factory.txt
```

- الخط العربي `assets/fonts/Cairo-Variable.ttf` (ترخيص SIL OFL 1.1) مرفق محلياً داخل المستودع؛ التحقق من بصمته عبر SHA-256 داخل `rights_manifest.json`.
- إذا لم يتوفر `/usr/bin/google-chrome` على جهاز آخر، مرر مسار Chromium عبر Playwright الافتراضي تلقائياً (أو أضف `chrome_path`).

## 2) التحقق قبل أي إنتاج

```bash
python3 -m unittest discover -s tests -v
python3 scripts/validate_registry.py registry/tools.json
python3 scripts/secret_scan.py src scripts tests configs assets reels docs
```

## 3) إنتاج نموذج R0001 أو أي ريل جديد

### أ) وضع التجربة (Visual + غير موسيقي SFX + ترجمة RTL + صوت Hamed غير تجاري إن أمكن)
```bash
python3 src/pipeline/build_reel.py reels/R0001_leidenfrost \
  --output-dir /tmp/reels_build/R0001 \
  --backend edge_tts_prototype \
  --allow-unproven-prototype-voice
```
> **تنبيه حقوق:** مخرجات `edge_tts_prototype` موسومة آلياً `commercial_eligible=false` و`publish_blocked=true` وتفشل حتماً في بوابة `--mode publish`.

### ب) استبدال فوري بصوت بشري مرخّص (بأمر واحد — بلا ذكاء اصطناعي!)
```bash
python3 src/pipeline/build_reel.py reels/R0001_leidenfrost \
  --output-dir /tmp/reels_build/R0001_human \
  --backend human_wav \
  --voice-wav path/to/consented_male_narration.wav \
  --consent-id OWNER-SALEEM-2026-01 \
  --resume
```
يقوم `voice_engine.py` بقص الصمت الزائد (>0.22s)، وضبط الصمت الابتدائي/الختامي، والتطبيع إلى `-14 LUFS / -1.5 dBTP`، ومزامنة الترجمة العربية بدقة، وتحديث `rights_manifest.runtime.json`.

### ج) وضع SILMA TTS v1 المحلي (MIT كود / Apache-2.0 أوزان)
```bash
python3 src/pipeline/build_reel.py reels/R0001_leidenfrost \
  --output-dir /tmp/reels_build/R0001_silma \
  --backend silma_local \
  --ref-wav path/to/owned_male_8s_ref.wav \
  --ref-text "النص المطابق للمرجع حرفياً" \
  --consent-id OWNER-REF-001
```
يُرفَض المرجع الافتراضي المدمج في مستودع SILMA آلياً داخل الكود؛ يجب استخدام تسجيل رجالي مملوك بإذن كتابي.

### د) وضع الصامت / انتظار الصوت (`WAITING_FOR_VOICE`)
```bash
python3 src/pipeline/build_reel.py reels/R0001_leidenfrost \
  --output-dir /tmp/reels_build/R0001_silent \
  --backend silent_master
```

## 4) فحص الجودة الموحد (Fail-Closed)

```bash
python3 src/quality/qa_gate.py \
  --video /tmp/reels_build/R0001/R0001_leidenfrost_prototype.mp4 \
  --spec reels/R0001_leidenfrost/reel_spec.json \
  --rights /tmp/reels_build/R0001/rights_manifest.runtime.json \
  --cues /tmp/reels_build/R0001/cues_karaoke.json \
  --contact-sheet /tmp/reels_build/R0001/contact.jpg \
  --shrink-sheet /tmp/reels_build/R0001/shrink_270px.jpg
```

## 5) الاستئناف والتعافي (Checkpoints & Rollback)

- يحفظ كل ريل ملف `state.json` في مجلد الإخراج مع بصمة SHA-256 لكل مرحلة. أعد تشغيل نفس الأمر مع `--resume` لاستكمال المرحلة الفاشلة فقط دون إعادة الرندر.
- **الاستعادة:** الفرع المستقل `feat/factory-v1-leidenfrost-pipeline` لم يحذف أو يعدّل أي ملف سابق من `main`. للعودة: `git checkout main`.
- لا تحفظ ملفات `.mp4` أو `.wav` أو `.env` داخل Git (متجاهَلة في `.gitignore`).
