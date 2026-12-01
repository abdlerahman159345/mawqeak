"""جلب البيانات الجغرافية من OpenStreetMap (Overpass API + Nominatim)."""
import hashlib
import json
import math
import os
import time

import requests

HEADERS = {"User-Agent": "mawqeak-university-project/1.0"}
OVERPASS_SERVERS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
]
CACHE_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "cache")

# نوع المشروع -> وسوم OSM للمنافسين
BUSINESS_TYPES = {
    "cafe": {"ar": "كافيه", "en": "Cafe", "tags": [("amenity", "cafe")]},
    "restaurant": {"ar": "مطعم", "en": "Restaurant",
                   "tags": [("amenity", "restaurant"), ("amenity", "fast_food")]},
    "pharmacy": {"ar": "صيدلية", "en": "Pharmacy", "tags": [("amenity", "pharmacy")]},
    "supermarket": {"ar": "سوبر ماركت", "en": "Supermarket",
                    "tags": [("shop", "supermarket"), ("shop", "convenience")]},
    "bakery": {"ar": "مخبز / حلويات", "en": "Bakery", "tags": [("shop", "bakery"), ("shop", "pastry")]},
    "gym": {"ar": "جيم", "en": "Gym", "tags": [("leisure", "fitness_centre")]},
    "clothes": {"ar": "محل ملابس", "en": "Clothing store", "tags": [("shop", "clothes")]},
    "clinic": {"ar": "عيادة / مركز طبي", "en": "Clinic",
               "tags": [("amenity", "clinic"), ("amenity", "doctors")]},
}

# أماكن بتجيب زباين (محركات الطلب) مع وزن كل نوع
ATTRACTORS = {
    "school": ("amenity", "school", 3),
    "university": ("amenity", "university", 6),
    "college": ("amenity", "college", 5),
    "hospital": ("amenity", "hospital", 5),
    "bank": ("amenity", "bank", 2),
    "marketplace": ("amenity", "marketplace", 4),
    "mosque": ("amenity", "place_of_worship", 1),
    "mall": ("shop", "mall", 6),
    "office": ("office", "*", 2),
}
TRANSIT = [("highway", "bus_stop"), ("amenity", "bus_station"),
           ("railway", "station"), ("railway", "halt"), ("public_transport", "platform")]


def geocode(query):
    r = requests.get("https://nominatim.openstreetmap.org/search",
                     params={"q": query, "format": "json", "limit": 5, "accept-language": "ar"},
                     headers=HEADERS, timeout=20)
    r.raise_for_status()
    return [{"name": x["display_name"], "lat": float(x["lat"]), "lon": float(x["lon"])} for x in r.json()]


def distance_m(lat1, lon1, lat2, lon2):
    """مسافة هافرساين بالمتر."""
    p = math.pi / 180
    a = (math.sin((lat2 - lat1) * p / 2) ** 2 +
         math.cos(lat1 * p) * math.cos(lat2 * p) * math.sin((lon2 - lon1) * p / 2) ** 2)
    return 2 * 6371000 * math.asin(math.sqrt(a))


def build_query(lat, lon, radius, business):
    around = f"(around:{radius},{lat},{lon})"
    parts = []
    for k, v in BUSINESS_TYPES[business]["tags"]:
        parts.append(f'nwr["{k}"="{v}"]{around};')
    for k, v, _ in ATTRACTORS.values():
        parts.append(f'nwr["{k}"]{around};' if v == "*" else f'nwr["{k}"="{v}"]{around};')
    for k, v in TRANSIT:
        parts.append(f'nwr["{k}"="{v}"]{around};')
    return "[out:json][timeout:40];(" + "".join(parts) + ");out center tags;"


def _call_overpass(query):
    last = None
    for attempt in range(2):
        for url in OVERPASS_SERVERS:
            try:
                r = requests.post(url, data={"data": query}, headers=HEADERS, timeout=45)
                if r.status_code == 200:
                    return r.json()
                last = f"{url} -> {r.status_code}"
            except (requests.RequestException, ValueError) as e:
                last = f"{url} -> {e}"
        time.sleep(3)
    raise RuntimeError("Overpass busy: " + str(last))


def _has(tags, key, value):
    return key in tags and (value == "*" or tags[key] == value)


def classify(el, business):
    tags = el.get("tags", {})
    for k, v in BUSINESS_TYPES[business]["tags"]:
        if _has(tags, k, v):
            return "competitor", 1
    for kind, (k, v, w) in ATTRACTORS.items():
        if _has(tags, k, v):
            return kind, w
    for k, v in TRANSIT:
        if _has(tags, k, v):
            return "transit", 1
    return None, 0


def fetch_poi_data(lat, lon, radius, business):
    """بيرجع الإحصائيات + قايمة الأماكن. بيحفظ النتيجة في كاش عشان Overpass أحياناً بيبقى زحمة."""
    key = hashlib.md5(f"{lat:.4f}{lon:.4f}{radius}{business}".encode()).hexdigest()
    path = os.path.join(CACHE_DIR, key + ".json")
    source = "live"
    # لو في نتيجة محفوظة من آخر 24 ساعة نستخدمها بدل ما نزحم السيرفر
    if os.path.exists(path) and time.time() - os.path.getmtime(path) < 86400:
        with open(path, encoding="utf-8") as f:
            return _build_result(json.load(f), lat, lon, business, "cache")
    try:
        raw = _call_overpass(build_query(lat, lon, radius, business))
        os.makedirs(CACHE_DIR, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(raw, f, ensure_ascii=False)
    except RuntimeError:
        if not os.path.exists(path):
            raise
        with open(path, encoding="utf-8") as f:
            raw = json.load(f)
        source = "cache"
    return _build_result(raw, lat, lon, business, source)


def _build_result(raw, lat, lon, business, source):
    places, seen = [], set()
    for el in raw.get("elements", []):
        pl = el.get("lat", el.get("center", {}).get("lat"))
        pn = el.get("lon", el.get("center", {}).get("lon"))
        if pl is None or pn is None:
            continue
        kind, weight = classify(el, business)
        if not kind or (el["type"], el["id"]) in seen:
            continue
        seen.add((el["type"], el["id"]))
        tags = el.get("tags", {})
        places.append({
            "kind": kind, "weight": weight,
            "name": tags.get("name:ar") or tags.get("name") or tags.get("name:en") or "",
            "lat": pl, "lon": pn,
            "distance_m": round(distance_m(lat, lon, pl, pn)),
        })
    places.sort(key=lambda p: p["distance_m"])

    comps = [p for p in places if p["kind"] == "competitor"]
    transit = [p for p in places if p["kind"] == "transit"]
    attract = [p for p in places if p["kind"] not in ("competitor", "transit")]
    stats = {
        "competitors_count": len(comps),
        "closest_competitor_dist_m": comps[0]["distance_m"] if comps else None,
        "competitors_within_150m": sum(1 for p in comps if p["distance_m"] <= 150),
        "transit_stations_count": len(transit),
        "footfall_attractors_count": len(attract),
        "attractors_weight": sum(p["weight"] for p in attract),
    }
    return {"stats": stats, "places": places, "source": source}
