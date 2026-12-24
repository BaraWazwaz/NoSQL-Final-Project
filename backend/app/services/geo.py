from __future__ import annotations

from math import asin, cos, radians, sin, sqrt

from ..models.common import GeoPoint


def distance_km(a: GeoPoint, b: GeoPoint) -> float:
    """Great-circle (haversine) distance."""
    dlat, dlng = radians(b.lat - a.lat), radians(b.lng - a.lng)
    h = sin(dlat / 2) ** 2 + cos(radians(a.lat)) * cos(radians(b.lat)) * sin(dlng / 2) ** 2
    return 6371.0088 * 2 * asin(sqrt(h))
