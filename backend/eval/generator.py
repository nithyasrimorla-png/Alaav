import random
from datetime import datetime, timezone, timedelta

from app.domain.models import Depot, Operation, Report, Team


LANDMARKS = [
    (28.6139, 77.2090, "Connaught Place"),
    (28.6562, 77.2410, "Red Fort"),
    (28.6127, 77.2773, "Akshardham"),
    (28.5355, 77.3910, "Noida Border"),
    (28.7041, 77.1025, "Rohini"),
]


def generate(seed: int, n_reports: int = 40, n_teams: int = 3,
             stock_factor: float = 0.8):
    rng = random.Random(seed)
    operation = Operation(f"eval-{seed}", f"Synthetic evaluation {seed}", temp_c=rng.randint(-1, 9),
                          wind_kmh=rng.randint(0, 20))
    depots = [Depot(f"d{i+1}", f"Synthetic Depot {i+1}", lat, lon, 0)
              for i, (lat, lon, _) in enumerate(LANDMARKS[:min(3, n_teams)])]
    if not depots:
        depots = [Depot("d1", "Synthetic Depot", *LANDMARKS[0][:2], 0)]
    teams = [Team(f"t{i+1}", f"Synthetic Team {i+1}",
                  depots[i % len(depots)].id, rng.randint(25, 60)) for i in range(n_teams)]
    demand = sum(rng.randint(5, 40) for _ in range(n_reports))
    stock = int(demand * stock_factor)
    per_depot = stock // len(depots)
    for depot in depots:
        depot.kit_stock = per_depot
    reports = []
    now = datetime(2026, 12, 14, 12, 0, tzinfo=timezone.utc)
    for i in range(n_reports):
        lat0, lon0, place = rng.choice(LANDMARKS)
        headcount = rng.randint(5, 40)
        children = rng.randint(0, min(5, headcount))
        elderly = rng.randint(0, min(5, headcount - children))
        medical = rng.randint(0, min(3, headcount - children - elderly))
        waiting = rng.randint(0, 360)
        reported_at = (now - timedelta(minutes=waiting)).isoformat()
        shelter = rng.choice(["none", "partial", "adequate"])
        reports.append(Report(f"r{i+1}", lat0 + rng.uniform(-0.04, 0.04),
                              lon0 + rng.uniform(-0.04, 0.04), place, headcount,
                              children, elderly, medical, shelter,
                              reported_at=reported_at))
    return operation, depots, teams, reports, now
