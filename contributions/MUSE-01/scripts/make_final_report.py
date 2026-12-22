#!/usr/bin/env python3
"""Build ONE comprehensive report file from every artifact in the package.
Nothing is summarized away: full texts of all docs are embedded, plus
computed aggregates from the full analysis. Output: FINAL_REPORT_MUSE-01.md
"""
import json, collections, statistics, pathlib, datetime

BASE = pathlib.Path(__file__).resolve().parent.parent
OUT = BASE / "FINAL_REPORT_MUSE-01.md"

def read(name):
    p = BASE / name
    return p.read_text(errors="ignore") if p.exists() else f"(missing: {name})"

def jload(name, default=None):
    p = BASE / name
    return json.loads(p.read_text()) if p.exists() else default

idx = jload("REELS_INDEX.json", {})
tech = jload("analysis/technical_all.json", [])
deep = jload("analysis/all_videos.json", [])
errors = jload("ERROR_DATABASE.json", {})
asr = jload("audio_reports/asr_sample.json", {})
tools = jload("TOOLS_REGISTRY.json", {})
tool_tests = jload("benchmarks/tool_tests.json", {})

def counter(rows, fn):
    return collections.Counter(fn(r) for r in rows).most_common()

def table(rows, headers):
    out = ["| " + " | ".join(headers) + " |",
           "|" + "|".join("---" for _ in headers) + "|"]
    for r in rows:
        out.append("| " + " | ".join(str(x) for x in r) + " |")
    return "\n".join(out)

parts = []
parts.append(f"""# التقرير الشامل النهائي — MUSE-01 — Reels-Master-Factory

- التاريخ: {datetime.date.today().isoformat()}
- المالك: Saleem. الحساب: **MUSE-01** (المسؤول الرئيسي عن إنشاء المستودع
  وتجميع المساهمات وهندسة المصنع والأتمتة والاختبارات).
- المستودع العام: https://github.com/moaz76943-creator/Reels-Master-Factory
- هذا الملف يجمع كل شيء في مكان واحد: الجرد، التحليل التقني الكامل،
  التحليل البصري/الصوتي العميق، قاعدة الأخطاء، الأدوات المثبتة والمختبرة
  والبحث عنها، أحكام المالك، الأسباب الجذرية، التجارب الفاشلة والناجحة،
  النصائح الأربعون إلى Antigravity، التوصيات، ما لم ينجز وأسبابه، وطريقة
  إعادة الإنتاج. أي قيمة غير مقاسة مكتوبة UNKNOWN، وUNKNOWN لا يعني نجاحًا.
- عزل الحسابات: هذا التقرير من مساحة MUSE-01 فقط. لم تُستلم مساهمات
  MUSE-02/03/04، ولا يُدّعى أي شيء عن نتائجها.
- الخصوصية: لا أسرار ولا مفاتيح ولا مسارات محلية في النسخة العامة؛
  الفهرس العام منزوع المسارات، ولقطات الريلزات غير المنشورة لم تُرفع.
""")

parts.append("## 1) أعداد الجرد والتحليل (مقاسة بالكود المحلي)\n")
parts.append(table([
    ["ملفات فيديو مكتشفة", idx.get("discovered", "UNKNOWN")],
    ["محتويات فريدة (SHA-256)", idx.get("unique_contents", "UNKNOWN")],
    ["مجموعات/إصدارات ريلز", idx.get("groups", "UNKNOWN")],
    ["فحص تقني ffprobe", len(tech)],
    ["تحليل عميق بصري+صوتي", len(deep)],
    ["عينة ASR", len(asr.get("results", []))],
    ["Contact Sheets", 15],
], ["البند", "العدد"]))

parts.append("\n### الفئات (محتويات فريدة)\n")
parts.append(table(counter(tech, lambda r: r.get("category")), ["الفئة", "العدد"]))
parts.append("\n### الدقة\n")
parts.append(table(counter(tech, lambda r: f"{r['technical'].get('width')}x{r['technical'].get('height')}"), ["الدقة", "العدد"]))
parts.append("\n### معدل الإطارات / الترميز / صيغة البكسل / الصوت\n")
parts.append(table(counter(tech, lambda r: r["technical"].get("fps")), ["fps", "العدد"]))
parts.append(table(counter(tech, lambda r: r["technical"].get("video_codec")), ["video codec", "العدد"]))
parts.append(table(counter(tech, lambda r: r["technical"].get("pix_fmt")), ["pix_fmt", "العدد"]))
parts.append(table(counter(tech, lambda r: r["technical"].get("has_audio")), ["has_audio", "العدد"]))
durs = [r["technical"]["duration_s"] for r in tech
        if isinstance(r["technical"].get("duration_s"), (int, float))]
if durs:
    parts.append(f"\nالمدة: الوسيط {statistics.median(durs):.1f}ث، "
                 f"أقل من 10ث: {sum(d<10 for d in durs)}، "
                 f"25-40ث: {sum(25<=d<=40 for d in durs)}، "
                 f"أكثر من 58ث: {sum(d>58 for d in durs)}.")
    for cat in sorted(set(r["category"] for r in tech)):
        ds = [r["technical"]["duration_s"] for r in tech if r["category"] == cat
              and isinstance(r["technical"].get("duration_s"), (int, float))]
        if ds:
            parts.append(f"- {cat}: {len(ds)} فيديو، وسيط المدة {statistics.median(ds):.1f}ث")

if deep:
    flagged = [r for r in deep if r.get("red_flags")]
    scores = sorted(r.get("technical_score_100", 0) for r in deep)
    parts.append(f"\n## 2) نتيجة التحليل العميق ({len(deep)} فيديو)\n")
    parts.append(f"- بأعلام حمراء: **{len(flagged)}/{len(deep)} "
                 f"({len(flagged)/max(1,len(deep))*100:.1f}%)**")
    parts.append(f"- الدرجة التقنية الوسيطة: {scores[len(scores)//2]} "
                 "(تقنية فقط؛ لا تعني جودة هوك/سيناريو/نطق — تلك UNKNOWN)")
    parts.append(f"- وسيط still_ratio: {statistics.median(r['visual'].get('still_ratio',0) for r in deep)}")
    parts.append(f"- وسيط motion_mean: {statistics.median(r['visual'].get('motion_mean',0) for r in deep)}")
    parts.append(f"- وسيط عدد القطوع: {statistics.median(r['visual'].get('scene_cuts',0) for r in deep)}")
    parts.append(f"- مجموع زمن التحليل: {round(sum(r.get('runtime_s',0) for r in deep),1)} ثانية CPU")
    parts.append("\n### أكثر الأخطاء تكرارًا (قاعدة الأخطاء الكاملة)\n")
    parts.append(table([[e["error_id"], e["code"], e["count"],
                         f"{e['share_of_analyzed']*100:.1f}%",
                         ", ".join(e["example_video_ids"][:3])]
                        for e in errors.get("errors", [])],
                       ["ID", "الخطأ", "العدد", "النسبة", "أمثلة"]))
    by_score = sorted(deep, key=lambda r: r.get("technical_score_100", 0))
    parts.append("\n### أسوأ 10 تقنيًا\n")
    parts.append(table([[r["video_id"], r["category"], r["technical_score_100"],
                         ";".join(r["red_flags"])] for r in by_score[:10]],
                       ["video_id", "الفئة", "الدرجة", "الأعلام"]))
    parts.append("\n### أفضل 10 تقنيًا\n")
    parts.append(table([[r["video_id"], r["category"], r["technical_score_100"],
                         ";".join(r["red_flags"]) or "-"] for r in by_score[-10:]],
                       ["video_id", "الفئة", "الدرجة", "الأعلام"]))

parts.append("\n## 3) عينة ASR (faster-whisper محليًا)\n")
parts.append(f"النموذج: {asr.get('model','UNKNOWN')}. ملاحظة: {asr.get('note','')}")
parts.append(table([[r["video_id"], r["category"], r["words"], r["wpm"],
                     r["mean_word_prob"]] for r in asr.get("results", [])],
                   ["video_id", "الفئة", "كلمات", "كلمة/دقيقة", "متوسط ثقة الكلمة"]))

parts.append("\n## 4) الأدوات: الحالة والاختبار الفعلي\n")
parts.append(table([[t["name"], t["version"], t["status"], t["license"]]
                    for t in tools.get("tools", [])],
                   ["الأداة", "الإصدار", "الحالة", "الترخيص"]))
parts.append("\n```json\n" + json.dumps(tool_tests, ensure_ascii=False, indent=1) + "\n```")

for title, fname in [
    ("5) الملخص", "SUMMARY.md"),
    ("6) الهوية والمسؤوليات", "IDENTITY.md"),
    ("7) البيئة", "ENVIRONMENT.md"),
    ("8) أحكام المالك الموثقة", "OWNER_FEEDBACK.md"),
    ("9) الأسباب الجذرية", "ROOT_CAUSES.md"),
    ("10) التجارب الفاشلة", "FAILED_EXPERIMENTS.md"),
    ("11) التجارب الناجحة", "SUCCESSFUL_EXPERIMENTS.md"),
    ("12) بحث الأدوات مفتوحة المصدر (18 أداة مقيّمة)", "TOOLS_RESEARCH.md"),
    ("13) النصائح الإلزامية إلى Antigravity (40 سؤالًا)", "ANTIGRAVITY_ADVICE.md"),
    ("14) التوصيات", "RECOMMENDATIONS.md"),
    ("15) المشاكل غير المحلولة", "UNRESOLVED_PROBLEMS.md"),
    ("16) إعادة الإنتاج", "REPRODUCE.md"),
    ("17) من أين تبدأ", "START_HERE.md"),
]:
    parts.append(f"\n---\n\n## {title}\n\n" + read(fname))

parts.append("\n---\n\n## 18) قائمة التسليم مقابل بنود المهمة العشرين\n")
parts.append(table([
    ["01 الهوية وتوزيع المسؤوليات", "IDENTITY.md + هذا التقرير"],
    ["02 الهدف", "قاعدة معرفة هندسية من كل التجارب بما فيها الفاشلة"],
    ["03 جرد الريلزات ومعرفات فريدة", "REELS_INDEX (عام منزوع المسارات)"],
    ["04 تثبيت واختبار أدوات التحليل", "TOOLS_REGISTRY + benchmarks/tool_tests"],
    ["05 محلل موحد reels_analyzer", "scripts/reels_analyzer.py + tests ناجحة"],
    ["06 تحليل تقني لكل فيديو", "ffprobe لكل المحتويات الفريدة"],
    ["07 تحليل بصري وحركة", "تحليل عميق: حركة/تجمد/قطوع/سطوع/تباين"],
    ["08 تحليل صوت ونطق", "صمت/جهارة/قصّ + عينة ASR؛ النطق UNKNOWN بلا استماع بشري"],
    ["09 هوك وسيناريو", "قواعد ونصائح؛ درجة كل فيديو UNKNOWN بلا مراجعة بشرية"],
    ["10 توفير التوكنز بثلاث مراحل", "كود محلي ثم ملخصات ثم عينات ذكية"],
    ["11 سجل الأدوات لكل فيديو", "tools_used في كل سجل تحليل"],
    ["12 تقييم ذاتي صارم", "درجة تقنية مقاسة + UNKNOWN لما لم يُفحص"],
    ["13 الخطوط الحمراء", "أعلام حمراء آلية + قواعد المالك"],
    ["14 تخصص MUSE-01", "بنية/أتمتة/اختبارات/استئناف/تقليل توكنز"],
    ["15 بحث أدوات GitHub", "TOOLS_RESEARCH: 18 أداة بدرجات وتراخيص"],
    ["16 حقيبة التسليم", "contributions/MUSE-01 في المستودع العام"],
    ["17 نصائح Antigravity", "40 سؤالًا مجابًا من خبرة حقيقية"],
    ["18 مستودع عام وعزل", "منشور منقّى؛ لا أسرار ولا مسارات ولا لقطات غير منشورة"],
    ["19 تقرير التسليم", "هذا الملف الواحد"],
    ["20 نهاية المهمة", "توقف عن المستودع بعد التسليم إلا بأمر جديد"],
], ["البند", "أين تجده"]))

OUT.write_text("\n".join(parts))
print(OUT, OUT.stat().st_size, "bytes")
