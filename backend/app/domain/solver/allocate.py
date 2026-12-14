from ..geo import travel_minutes
from ..models import Depot, Operation, Report, Team
from ..scoring import priority_score


def allocate(reports: list[Report], depots: list[Depot], teams: list[Team],
             operation: Operation, now=None) -> dict[str, int]:
    """Allocate kits from reachable depots to reports by descending priority."""
    remaining_depot = {depot.id: max(0, depot.kit_stock) for depot in depots}
    depot_team_ids = {depot.id: {team.id for team in teams if team.status == "available" and team.depot_id == depot.id}
                      for depot in depots}
    remaining_report = {report.id: 0 for report in reports}
    ranked = sorted(reports, key=lambda r: priority_score(r, operation, now).total, reverse=True)
    for report in ranked:
        candidates = []
        for depot in depots:
            if remaining_depot[depot.id] <= 0 or not depot_team_ids[depot.id]:
                continue
            travel = travel_minutes(depot.lat, depot.lon, report.lat, report.lon)
            if travel * 2 + operation.service_minutes <= operation.shift_minutes:
                candidates.append((travel, depot))
        if not candidates:
            continue
        _, depot = min(candidates, key=lambda item: item[0])
        kits = min(report.headcount, remaining_depot[depot.id])
        remaining_depot[depot.id] -= kits
        remaining_report[report.id] += kits
    return remaining_report
