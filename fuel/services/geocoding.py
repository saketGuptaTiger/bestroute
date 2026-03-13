from __future__ import annotations

import json

from django.utils.crypto import salted_hmac

from fuel.models import GeocodeCache
from fuel.services.http import get_json


# Forward geocoding (no key): Open-Meteo geocoding endpoint.
OPEN_METEO_GEOCODE = "https://geocoding-api.open-meteo.com/v1/search"

# Reverse geocoding (no key): BigDataCloud reverse geocode client endpoint.
BIGDATACLOUD_REVERSE = "https://api.bigdatacloud.net/data/reverse-geocode-client"


def _cache_key(prefix: str, payload: dict) -> str:
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    digest = salted_hmac(prefix, raw).hexdigest()
    return f"{prefix}:{digest}"


def _get_cached_or_fetch(key: str, url: str, params: dict) -> dict:
    cached = GeocodeCache.objects.filter(key=key).first()
    if cached:
        return cached.response_json
    data = get_json(url, params=params)
    GeocodeCache.objects.create(key=key, response_json=data)
    return data


def geocode_us_place(query: str) -> dict[str, float]:
    """
    Forward geocode a US location string to {"lat": ..., "lon": ...}.
    """
    def _fetch(name: str) -> dict[str, float] | None:
        params = {
            "name": name,
            "count": 1,
            "language": "en",
            "format": "json",
            "country_code": "US",
        }
        key = _cache_key("openmeteo:search", params)
        data = _get_cached_or_fetch(key, OPEN_METEO_GEOCODE, params)
        results = (data or {}).get("results") or []
        if not results:
            return None
        r0 = results[0]
        return {"lat": float(r0["latitude"]), "lon": float(r0["longitude"])}

    # Open-Meteo is fairly strict about the "name" field; try a couple of variants.
    variants = [
        query,
        query.replace(",", " "),
        query.split(",", 1)[0].strip(),
    ]
    for v in variants:
        if not v:
            continue
        hit = _fetch(v)
        if hit:
            return hit
    raise ValueError(f"Could not geocode location: {query}")


def reverse_geocode_us_state(lat: float, lon: float) -> str:
    """
    Reverse geocode coordinates to a 2-letter US state code.
    """
    params = {"latitude": lat, "longitude": lon, "localityLanguage": "en"}
    key = _cache_key("bigdatacloud:reverse", params)
    data = _get_cached_or_fetch(key, BIGDATACLOUD_REVERSE, params)
    code = (data or {}).get("principalSubdivisionCode")  # e.g. "US-TX"
    if not code or not isinstance(code, str) or "-" not in code:
        raise ValueError("Reverse geocoding did not return a subdivision code.")
    country, state = code.split("-", 1)
    if country.upper() != "US" or len(state) != 2:
        raise ValueError("Reverse geocoding did not return a US state code.")
    return state.upper()

