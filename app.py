"""مَوقِعك - تحليل اختيار الموقع. تشغيل: python app.py"""
from concurrent.futures import ThreadPoolExecutor

from flask import Flask, jsonify, render_template, request

from core import osm, report, scoring

app = Flask(__name__)


@app.get("/")
def index():
    return render_template("index.html", business_types=osm.BUSINESS_TYPES)


@app.get("/api/geocode")
def geocode():
    q = request.args.get("q", "").strip()
    if len(q) < 2:
        return jsonify({"error": "empty query"}), 400
    try:
        return jsonify(osm.geocode(q))
    except Exception:
        return jsonify({"error": "geocode failed"}), 502


@app.post("/api/analyze")
def analyze():
    body = request.get_json(silent=True) or {}
    try:
        req = {
            "lat": float(body["lat"]), "lon": float(body["lon"]),
            "radius": int(body.get("radius", 500)),
            "business": body.get("business", "cafe"),
        }
    except (KeyError, ValueError, TypeError):
        return jsonify({"error": "bad input"}), 400
    if req["business"] not in osm.BUSINESS_TYPES or not (-90 <= req["lat"] <= 90) \
            or not (-180 <= req["lon"] <= 180) or not (100 <= req["radius"] <= 2000):
        return jsonify({"error": "bad input"}), 400

    try:
        data = osm.fetch_poi_data(req["lat"], req["lon"], req["radius"], req["business"])
    except RuntimeError:
        return jsonify({"error": "data_busy"}), 503

    scores = scoring.calculate_scores(data["stats"])
    status = scoring.recommendation(scores["final_weighted_score"])
    # كتابة التقرير بالعربي والإنجليزي بالتوازي
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = {lang: pool.submit(report.write_report, req, data["stats"], scores, status, lang)
                   for lang in ("ar", "en")}
        reports = {lang: f.result() for lang, f in futures.items()}
    reviews = {lang: report.review_report(r, data["stats"], scores, req) for lang, r in reports.items()}

    return jsonify({
        "request": req, "stats": data["stats"], "scores": scores,
        "status": status, "reports": reports, "reviews": reviews,
        "places": data["places"][:150], "data_source": data["source"],
    })


if __name__ == "__main__":
    app.run(debug=True, port=5000)
