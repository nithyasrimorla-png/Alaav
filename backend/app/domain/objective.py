from .models import Operation


def decay(arrival_minute: float, shift_minutes: int) -> float:
    if shift_minutes <= 0:
        return 0.0
    value = 1 - 0.4 * arrival_minute / shift_minutes
    return max(0.6, min(1.0, value))


def objective_score(priority_weighted_value: float, total_travel_minutes: float, lam: float = 2.0) -> float:
    return priority_weighted_value - lam * total_travel_minutes
