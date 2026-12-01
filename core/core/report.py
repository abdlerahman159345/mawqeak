"""كاتب التقرير + المراجع.

الكاتب هنا بيبني التقرير من قوالب جاهزة من الأرقام بس.
لو عايز تربطه بنموذج ذكاء اصطناعي، غيّر دالة write_report وخلي المراجع يفضل شغال.
"""
import re

from .osm import BUSINESS_TYPES

LABELS = {
    "RECOMMENDED": {"ar": "موصى به", "en": "Recommended"},
    "CONDITIONAL": {"ar": "موصى به بشروط", "en": "Recommended with conditions"},
    "NOT_RECOMMENDED": {"ar": "غير موصى به", "en": "Not recommended"},
}


def write_report(request, stats, scores, status, lang):
    biz = BUSINESS_TYPES[request["business"]][lang]
    c, t, a = stats["competitors_count"], stats["transit_stations_count"], stats["footfall_attractors_count"]
    near = stats["closest_competitor_dist_m"]
    score = scores["final_weighted_score"]
    r = request["radius"]
    pros, cons = [], []

    if c <= 3:
        pros.append((f"عدد المنافسين قليل ({c}) في نطاق {r} متر.", f"Few competitors ({c}) within {r} m."))
    if t >= 3:
        pros.append((f"في {t} محطة مواصلات قريبة، يعني وصول سهل للزباين.",
                     f"{t} transit stops nearby, so customers can reach you easily."))
    if a >= 5:
        pros.append((f"في {a} مكان جذب (مدارس، بنوك، أسواق...) حوالين الموقع.",
                     f"{a} attractors (schools, banks, markets...) around the site."))
    if not pros:
        pros.append(("الموقع مفيهوش نقاط قوة واضحة من البيانات المتاحة.",
                     "No clear strengths in the available data."))

    if c >= 6:
        cons.append((f"المنافسة عالية: {c} منافس في نفس النطاق.", f"High competition: {c} competitors in range."))
    if stats["competitors_within_150m"] > 0:
        cons.append((f"في {stats['competitors_within_150m']} منافس على بعد 150 متر أو أقل.",
                     f"{stats['competitors_within_150m']} competitors within 150 m."))
    if t == 0:
        cons.append(("مفيش محطات مواصلات مسجلة في النطاق.", "No transit stops recorded in range."))
    if a < 3:
        cons.append((f"أماكن الجذب قليلة ({a}).", f"Few attractors ({a})."))
    if not cons:
        cons.append(("مفيش مخاطر كبيرة ظاهرة من البيانات، بس لازم زيارة ميدانية.",
                     "No major risks in the data, but a site visit is still needed."))

    i = 0 if lang == "ar" else 1
    near_txt = ""
    if near is not None:
        near_txt = (f" أقرب منافس على بعد {near} متر." if lang == "ar"
                    else f" The closest competitor is {near} m away.")
    if lang == "ar":
        tip = {"RECOMMENDED": "الموقع مناسب، ابدأ بدراسة الإيجار والتكاليف.",
               "CONDITIONAL": "الموقع ممكن ينفع بس لازم تميّز مشروعك عن المنافسين وتزور المكان بنفسك.",
               "NOT_RECOMMENDED": "الأفضل تدوّر على موقع تاني أو تغيّر نوع المشروع."}[status]
        text = (f"## ملخص الموقع\nنوع المشروع: {biz}. الإحداثيات: {request['lat']:.5f}, {request['lon']:.5f}. "
                f"نصف قطر التحليل: {r} متر.\n\n"
                f"## النتيجة العامة\nالدرجة: {score} من 100.\n\n"
                f"## تحليل المنافسة\nعدد المنافسين: {c}.{near_txt} مؤشر المنافسة: {scores['competition_index']}.\n\n"
                f"## تحليل الطلب\nمحطات المواصلات: {t}. أماكن الجذب: {a}. درجة الطلب: {scores['demand_score']}.\n\n"
                f"## نقاط القوة\n" + "\n".join("- " + p[0] for p in pros) +
                "\n\n## المخاطر\n" + "\n".join("- " + p[0] for p in cons) +
                f"\n\n## التوصية\n{LABELS[status]['ar']}. {tip}")
    else:
        tip = {"RECOMMENDED": "The site looks good. Next, study rent and costs.",
               "CONDITIONAL": "It could work, but differentiate from competitors and visit the site first.",
               "NOT_RECOMMENDED": "Better to look for another site or change the business type."}[status]
        text = (f"## Site summary\nBusiness: {biz}. Coordinates: {request['lat']:.5f}, {request['lon']:.5f}. "
                f"Radius: {r} m.\n\n"
                f"## Overall score\nScore: {score} out of 100.\n\n"
                f"## Competition\nCompetitors: {c}.{near_txt} Competition index: {scores['competition_index']}.\n\n"
                f"## Demand\nTransit stops: {t}. Attractors: {a}. Demand score: {scores['demand_score']}.\n\n"
                f"## Strengths\n" + "\n".join("- " + p[1] for p in pros) +
                "\n\n## Risks\n" + "\n".join("- " + p[1] for p in cons) +
                f"\n\n## Recommendation\n{LABELS[status]['en']}. {tip}")
    return {
        "summary_text": text,
        "recommendation_status": status,
        "key_takeaways": [p[i] for p in pros[:2]] + [p[i] for p in cons[:1]],
    }


def review_report(report, stats, scores, request):
    """بيتأكد إن كل رقم في التقرير موجود فعلاً في بيانات التحليل (يمنع الأرقام المخترعة)."""
    allowed = {str(v) for v in stats.values() if v is not None}
    allowed |= {str(v) for v in scores.values()}
    allowed |= {str(int(v)) if float(v).is_integer() else str(v) for v in scores.values()}
    allowed |= {str(request["radius"]), "100", "150", f"{request['lat']:.5f}", f"{request['lon']:.5f}"}
    for key in ("lat", "lon"):
        allowed |= set(re.findall(r"\d+", f"{request[key]:.5f}"))
    numbers = re.findall(r"\d+(?:\.\d+)?", report["summary_text"])
    unknown = [n for n in numbers if n not in allowed]
    return {"ok": not unknown, "unknown_numbers": unknown}
