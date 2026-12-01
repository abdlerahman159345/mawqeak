from core import report, scoring

STATS = {"competitors_count": 4, "closest_competitor_dist_m": 180, "competitors_within_150m": 0,
         "transit_stations_count": 3, "footfall_attractors_count": 6, "attractors_weight": 12}
REQ = {"lat": 31.0522, "lon": 31.3731, "radius": 500, "business": "cafe"}


def test_scores_in_range():
    s = scoring.calculate_scores(STATS)
    assert 0 <= s["final_weighted_score"] <= 100
    assert s["competition_index"] == 68.0


def test_more_competitors_lower_score():
    worse = dict(STATS, competitors_count=10)
    assert scoring.calculate_scores(worse)["final_weighted_score"] < scoring.calculate_scores(STATS)["final_weighted_score"]


def test_recommendation_levels():
    assert scoring.recommendation(80) == "RECOMMENDED"
    assert scoring.recommendation(50) == "CONDITIONAL"
    assert scoring.recommendation(10) == "NOT_RECOMMENDED"


def test_reviewer_accepts_real_report_and_rejects_fake_number():
    s = scoring.calculate_scores(STATS)
    status = scoring.recommendation(s["final_weighted_score"])
    for lang in ("ar", "en"):
        rep = report.write_report(REQ, STATS, s, status, lang)
        assert report.review_report(rep, STATS, s, REQ)["ok"]
        rep["summary_text"] += " 9999"
        assert not report.review_report(rep, STATS, s, REQ)["ok"]
