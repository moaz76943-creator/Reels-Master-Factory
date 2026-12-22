# ARABIC_VOICE_LICENSE_MATRIX — MUSE-03
تاريخ التحقق: 2026-12-22. القاعدة: مجانية الأداة ليست إثبات حقوق. كل طبقة منفصلة:
محرك/كود، نموذج/أوزان، بيانات تدريب، صوت/هوية، مخرجات. التصنيف: VERIFIED/DOCUMENTED/UNKNOWN/REJECTED.
**لا صوت معتمد تجارياً في هذه القائمة حتى دليل واضح مكتوب.**

| المرشح | المحرك/الكود | النموذج/الأوزان | البيانات | الصوت/الهوية | المخرجات تجارياً | المصدر الرسمي | الحكم |
|---|---|---|---|---|---|---|---|
| edge-tts + Hamed (ar-SA-HamedNeural) | مكتبة LGPL/MIT — DOCUMENTED | خدمة Microsoft، لا أوزان محلية — UNKNOWN | UNKNOWN | صوت Microsoft — UNKNOWN حق تجاري | **UNKNOWN — لا حق منشور لمخرجات Edge Read Aloud** | github.com/rany2/edge-tts | DOCUMENTED جودة/نطق بشرياً، **غير معتمد تجارياً** |
| Azure AI Speech (نفس عائلة أصوات Microsoft) | خدمة مدفوعة رسمية — DOCUMENTED | DOCUMENTED تعاقدياً | UNKNOWN | DOCUMENTED تعاقدياً | DOCUMENTED ضمن شروط Azure المدفوعة | learn.microsoft.com/azure/ai-services/speech-service | مرشح رسمي يحتاج إنفاقاً وموافقة مالك |
| Gemini TTS Charon | خدمة Google — DOCUMENTED | UNKNOWN | UNKNOWN | UNKNOWN تجارياً | UNKNOWN | ai.google.dev | مقبول سماعاً 84/100، محبوس حصة/حقوق |
| SILMA TTS | MIT — DOCUMENTED | Apache-2.0 — DOCUMENTED | عامة+مملوكة غير مفصلة — UNKNOWN | مرجع مدمج UNKNOWN؛ مرجع مملوك شرط | UNKNOWN حتى حسم مرجع/بيانات | github.com/SILMA-AI/silma-tts | تجربة مضبوطة فقط |
| Habibi-TTS MSA | DOCUMENTED بحثياً | بعض الأوزان CC-BY-NC-SA — REJECTED تجارياً | UNKNOWN | يحتاج مرجعاً بإذن كتابي | REJECTED بتلك الأوزان | سجلات بحث 2026-12-17 | REJECTED تجارياً |
| Chatterbox Multilingual | MIT — DOCUMENTED | MIT — DOCUMENTED | UNKNOWN | استنساخ: إذن مرجع إلزامي | DOCUMENTED بشرط مرجع مأذون | github.com/resemble-ai/chatterbox | مرشح مقارنة؛ متقاعد/ثقيل CPU |
| Piper ar_JO-kareem | GPL محرك — DOCUMENTED | صوت بلا ترخيص ممنوح — UNKNOWN | arabicttstrain غير مذكور + سلسلة lessac مستثنية تجارياً | UNKNOWN | REJECTED | github.com/OHF-Voice/piper1-gpl | REJECTED جودة وحقوقاً |
| Coqui XTTS-v2 | MPL كود | CPML غير تجاري شامل المخرجات — REJECTED | UNKNOWN | استنساخ | REJECTED | coqui-ai/TTS | REJECTED منعاً باتاً |
| CosyVoice / Qwen3-TTS | Apache-2.0 | Apache-2.0 | UNKNOWN | — | لا عربي أصلاً | GitHub الرسمي لكلٍّ | REJECTED لهذا المشروع |
| Supertonic3 / Tiny Voca / Taim | UNKNOWN/غير محسوم | UNKNOWN | UNKNOWN | UNKNOWN | REJECTED | سجلات سماع مالك | REJECTED |
| تسجيل بشري مأذون (مالك/معلق بعقد) | — | — | — | VERIFIED بعقد/إذن مكتوب | VERIFIED بالعقد | عقد موقّع | الطريق الأنظف حقوقياً إن توفر |

## قائمة الأصوات الرجالية العربية المرشحة للاختبار (بترتيب الأولوية)
1. SILMA بمرجع رجالي مملوك الحقوق كتابةً — قياس CPU/جودة أولاً.
2. Chatterbox بمرجع مأذون — مقارنة ثانية، مع عيب همزات موثق محلياً.
3. Azure رسمي مدفوع — بموافقة إنفاق صريحة فقط.
4. تسجيل بشري بعقد — مرجع جودة وحقوق.
5. Hamed/Charon — مرجعا جودة ومقارنة فقط حتى دليل حقوق مكتوب.
ممنوع: أي استنساخ بلا إذن موثق، أي صوت مجهول الطبقات في إنتاج مُدرّ.
