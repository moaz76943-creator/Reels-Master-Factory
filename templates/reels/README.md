# Ready-to-Use Reel Templates (`templates/reels/`)

أربعة قوالب احترافية جاهزة للتشغيل الفوري، مشرقة، متنوعة، وقابلة للتخصيص عبر `blueprint.json` دون كتابة محرك جديد:

| القالب | المحرك | الأسلوب البصري | الموضوع النموذجي |
|---|---|---|---|
| `T01_3d_cutaway_machine` | `threejs_studio` | مقطع ميكانيكي 3D بورشة دافئة + تروس وعداد وصمام وبخار | كيف لا تنفجر طنجرة الضغط؟ |
| `T02_3d_ab_experiment` | `threejs_studio` | تجربة مقارنة بمقلاتين 3D في مطبخ مضيء بالبلاط | ليش الأكل يلزق بالمقلاة؟ |
| `T03_3d_micro_plunge` | `threejs_studio` | غوص مجهري 3D في غابة أعمدة شمعية سداسية | لماذا لا تتسخ ورقة اللوتس؟ |
| `T04_editorial_story` | `editorial_studio` | قصة بصرية ملونة (6 عوالم لونية متباينة، سريع جداً) | لماذا يحمل القوس الحجري أطناناً بدون إسمنت؟ |

## إنشاء ريل جديد بأمر واحد
```bash
python3 scripts/init_reel_from_template.py \
  --template T01_3d_cutaway_machine \
  --reel-id R0002_my_topic \
  --title "عنوان الفيديو" \
  --topic "وصف قصير"
```

## معاينة الصور قبل أي رندر طويل (Stills-First)
```bash
# لمحرك Three.js Studio (T01..T03)
python3 src/visual/engines/threejs_studio.py \
  --scene src/visual/templates/t01_cutaway_machine.js \
  --blueprint templates/reels/T01_3d_cutaway_machine/blueprint.json \
  --stills 0.8,5.8,11.5,18.0,24.8,30.5 -o /tmp/reels_build/t01_stills

# لمحرك Editorial Studio (T04)
python3 src/visual/engines/editorial_studio.py \
  --scene src/visual/templates/t04_editorial_story.js \
  --blueprint templates/reels/T04_editorial_story/blueprint.json \
  --stills 0.8,5.8,11.5,18.0,24.8,30.5 -o /tmp/reels_build/t04_stills
```
