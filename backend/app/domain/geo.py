import math
from typing import Iterable

HAVERSINE_KM_FACTOR = 1.0
DETOUR_FACTOR = 1.3
NIGHT_SPEED_KMH = 25.0


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    radius_km = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return radius_km * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def travel_minutes(lat1: float, lon1: float, lat2: float, lon2: float,
                   detour: float = DETOUR_FACTOR, speed: float = NIGHT_SPEED_KMH) -> float:
    return haversine_km(lat1, lon1, lat2, lon2) * detour / speed * 60


def distance_matrix(points: list[tuple[float, float]],
                    detour: float = DETOUR_FACTOR, speed: float = NIGHT_SPEED_KMH) -> list[list[float]]:
    return [[travel_minutes(a[0], a[1], b[0], b[1], detour, speed) for b in points] for a in points]
