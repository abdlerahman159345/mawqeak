"""حساب الدرجة بمعادلات عادية (من غير ذكاء اصطناعي)."""

W_DEMAND = 0.6
W_COMPETITION = 0.4


def calculate_scores(stats):
    # المنافسة: كل منافس بيخصم 8 نقاط، ولو في منافسين قريبين (أقل من 150م) بنخصم 7 زيادة لكل واحد
    comp = 100 - stats["competitors_count"] * 8 - stats["competitors_within_150m"] * 7
    comp = max(0, min(100, comp))

    # الطلب: محطات المواصلات * 6 + وزن أماكن الجذب * 3 (بحد أقصى 100)
    demand = stats["transit_stations_count"] * 6 + stats["attractors_weight"] * 3
    demand = max(0, min(100, demand))

    final = demand * W_DEMAND + comp * W_COMPETITION
    return {
        "competition_index": round(comp, 1),
        "demand_score": round(demand, 1),
        "final_weighted_score": round(final, 1),
    }


def recommendation(score):
    if score >= 70:
        return "RECOMMENDED"
    if score >= 45:
        return "CONDITIONAL"
    return "NOT_RECOMMENDED"
