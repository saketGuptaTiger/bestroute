from __future__ import annotations

import math


def _haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371000.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def point_at_distance_meters(points: list[tuple[float, float]], target_m: float) -> tuple[float, float]:
    """
    Returns an interpolated (lat, lon) along a polyline at approximately target_m
    meters from the start, using haversine distances between vertices.
    """
    if not points:
        raise ValueError("Route geometry is empty.")
    if target_m <= 0:
        return points[0]

    traveled = 0.0
    for i in range(len(points) - 1):
        lat1, lon1 = points[i]
        lat2, lon2 = points[i + 1]
        seg = _haversine_m(lat1, lon1, lat2, lon2)
        if traveled + seg >= target_m and seg > 0:
            t = (target_m - traveled) / seg
            lat = lat1 + (lat2 - lat1) * t
            lon = lon1 + (lon2 - lon1) * t
            return (lat, lon)
        traveled += seg

    return points[-1]

