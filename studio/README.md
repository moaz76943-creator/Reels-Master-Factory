# استوديو تجارب الريلز العربية

مجلد مستقل اختياري. لا يغيّر الجدولة ولا يحتاج حساب نموذج عند تشغيله. يتطلّب بيئة Python مع FFmpeg وffprobe ودعم libx264 وRAQM. شغّله من جذر المستودع. استخدم مجلد مخرجات خاصاً لكل وكيل خارج المستودع.

```bash
python -m pip install -r studio/requirements.txt
out=$(mktemp -d)
echo "$out"
# Skip these three lines when REEL_FONT already points at a local Cairo font.
export REEL_FONT="$out/Cairo.ttf"
curl -fsSL https://raw.githubusercontent.com/moaz76943-creator/Reels-Master-Factory/4d331c6d8da146839742862e9203291cc40246d1/assets/fonts/Cairo-Variable.ttf -o "$REEL_FONT"
echo "667c987182391c91f4e57a2f455b1794fb5e3ee6ca4ef3383e86bb690fa9c964  $REEL_FONT" | sha256sum -c - || exit 1

python -m unittest discover -s studio
python studio/hooks.py orbit "$out/options.png"
python studio/render.py orbit "$out/orbit.mp4"
python studio/review.py "$out/orbit.mp4"
python studio/render.py race "$out/race.mp4"
python studio/review.py "$out/race.mp4"
```

جرّب افتتاحية أخرى بإضافة `--hook 'هل يفوز الأقصر؟'` إلى أمر رسم السباق باسم إخراج جديد. تعرض لوحة الخيارات ثلاث لحظات بعبارات مختلفة للمقارنة الأولية. لتغيير السطر الثاني أو التوقيت عدّل COPY والمشهد معاً. لا تدل اللوحة على رأي الجمهور.

لتركيب تسجيل رجالي مأذون بالمزامنة الصحيحة دون إعادة الرسم استخدم نسخة مطابقة للفكرة والتوقيت. يُستبدل مسار الصوت كاملاً. لا يفحص البرنامج الإذن أو جودة النطق أو تطابق الكلمات. لا ترفع التسجيلات أو المخرجات إلى المستودع.

```bash
python studio/render.py orbit "$out/review.mp4" --picture "$out/orbit.mp4" --voice "$out/approved.wav"
python studio/review.py "$out/review.mp4"
```

الفحص يفك ترميز الملف ويولّد لوحة من 30 لقطة ويقيس الصوت. مؤشّر انخفاض التغيّر عند ‎-50 dB يُراجع بصرياً مع فحص المصنع المستقل عند ‎-60 dB. لا اعتماد آلي ولا نشر. نسخ التجربة بلا راوٍ.

## نطاق التجربة ومصادرها

- orbit يعرض حركة على ثمانية أقطار. [شرح هندسي](https://math.ucr.edu/%68ome/baez/rolling/rolling_3.html).
- race محاكاة نقطتين تنزلقان من السكون بلا احتكاك مع فرق ارتفاع متساوٍ. المساران مزاحان رأسياً لتفادي تداخل الكرتين. الزمن معروض بمقياس تعليمي والإعادة أبطأ. [عرض فيزيائي](https://www.memphis.edu/physics/demonstrations/brachistochrone.php).
- تمت مراجعة المرجعين في 2026-12-22. الرسومات والمؤثرات مولّدة برمجياً. الخط Cairo من مشروع Cairo بترخيص SIL OFL 1.1، لا يُوزّع ضمن هذا المجلد. لا أوزان ولا أصوات أشخاص. راجع حقوق أي أصل تضيفه.
- هذان مشهدان ثنائيا الأبعاد بتظليل يوحي بالحجم. أي موضوع جديد يحتاج مشهداً مناسباً وتجربة فعلية. لا تغيّر الكلمات فوق مشهد لا يمثّلها.
