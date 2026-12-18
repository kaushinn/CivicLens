import json
import math
from functools import lru_cache
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from flask import Blueprint, abort, jsonify, request

places = Blueprint("places", __name__)


@lru_cache(maxsize=256)
def search(query):
    params = urlencode(dict(q=query, limit=6, lat=21.19, lon=81.34))
    req = Request("https://photon.komoot.io/api/?" + params, headers={"User-Agent": "CivicLens capstone/1.0"})
    with urlopen(req, timeout=5) as response:
        features = json.load(response)["features"]
    results = []
    for feature in features:
        props = feature.get("properties") or {}
        point = (feature.get("geometry") or {}).get("coordinates", [])
        if len(point) != 2 or not all(isinstance(v,(float,int)) and math.isfinite(v) for v in point):
            continue
        lon, lat = point
        if abs(lat)>90 or abs(lon)>180:
            continue
        fields = [props.get(k) for k in ("name","street","district","city","state","country")]
        label = ", ".join(dict.fromkeys(value for value in fields if isinstance(value,str) and value))
        if label:
            results.append(dict(label=label, lat=lat, lon=lon))
    return results


@places.get("/api/places")
def lookup():
    query = request.args.get("q","").strip()
    if not 2 <= len(query) <= 160:
        abort(400,"Enter a place name between 2 and 160 characters.")
    try:
        return jsonify(search(query))
    except (OSError, ValueError, KeyError, TypeError):
        abort(503,"Place search is unavailable. Try again or choose the location on the map.")
