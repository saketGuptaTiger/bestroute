from __future__ import annotations

import polyline

from fuel.services.http import get_json


OSRM_BASE = "https://router.project-osrm.org"


def osrm_route(lat1: float, lon1: float, lat2: float, lon2: float) -> dict:
    """
    One-call route fetch via OSRM public demo server.

    This function is the only place we talk to the routing API,
    which guarantees a single external routing call per request.
    Returns:
      - distance_m (float)
      - duration_s (float)
      - geometry_polyline6 (str)
      - geometry_points: list[(lat, lon)]
      - bbox: [minLon, minLat, maxLon, maxLat]
    """
    coords = f"{lon1},{lat1};{lon2},{lat2}"
    params = {
        "overview": "full",
        "geometries": "polyline6",
        "steps": "false",
        "annotations": "false",
    }
    data = get_json(f"{OSRM_BASE}/route/v1/driving/{coords}", params=params)
    routes = data.get("routes") or []
    if not routes:
        raise ValueError("No route returned by OSRM.")
    r0 = routes[0]

    geom = r0["geometry"]
    pts = polyline.decode(geom, precision=6)
    lats = [p[0] for p in pts]
    lons = [p[1] for p in pts]
    bbox = [min(lons), min(lats), max(lons), max(lats)]

    return {
        "distance_m": float(r0["distance"]),
        "duration_s": float(r0["duration"]),
        "geometry_polyline6": geom,
        "geometry_points": pts,
        "bbox": bbox,
    }

