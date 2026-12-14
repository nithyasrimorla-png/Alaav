from ..geo import travel_minutes
from ..models import Depot, Operation, Plan, Report, Route, Stop, Team
from ..scoring import priority_score
from ..objective import decay
from .explain import explain_stop


def construct(operation: Operation, reports: list[Report], depots: list[Depot],
              teams: list[Team], allocated: dict[str, int], seed: int = 0,
              strategy: str = "alaav", now=None) -> tuple[Plan, dict[str, int]]:
    depots_by_id = {d.id: d for d in depots}
    available = [team for team in teams if team.status == "available"]
    routes = {team.id: Route(team.id, team.name, team.depot_id) for team in available}
    kits_left_team = {team.id: team.capacity_kits for team in available}
    kits_left_depot = {depot.id: depot.kit_stock for depot in depots}
    remaining = {r.id: max(0, allocated.get(r.id, 0)) for r in reports}
    delivered = {r.id: 0 for r in reports}
    scores = {r.id: priority_score(r, operation, now) for r in reports}

    ranked = sorted(reports, key=lambda r: (
        r.id if strategy == "nearest" else -scores[r.id].total,
        r.place_name
    ))
    if strategy == "alaav":
        ranked.sort(key=lambda r: scores[r.id].total, reverse=True)

    for report in ranked:
        demand = remaining[report.id]
        if demand <= 0:
            continue
        for team in available:
            if demand <= 0:
                break
            depot = depots_by_id.get(team.depot_id)
            if depot is None:
                continue
            route = routes[team.id]
            if kits_left_team[team.id] <= 0 or kits_left_depot[depot.id] <= 0:
                continue
            one_way = travel_minutes(depot.lat, depot.lon, report.lat, report.lon)
            if one_way * 2 + operation.service_minutes * (len(route.stops) + 1) > operation.shift_minutes:
                continue
            take = min(demand, kits_left_team[team.id], kits_left_depot[depot.id])
            kits_left_team[team.id] -= take
            kits_left_depot[depot.id] -= take
            demand -= take
            remaining[report.id] -= take
            delivered[report.id] += take
            arrival = one_way
            route.stops.append(Stop(report.id, report.place_name, report.lat, report.lon, take,
                                    arrival, explain_stop(report, scores[report.id]), scores[report.id].total))
        depot = depots_by_id.get(routes[available[0].id].depot_id) if available else None
    for route in routes.values():
        depot = depots_by_id.get(route.depot_id)
        if depot:
            elapsed = 0.0
            lat, lon = depot.lat, depot.lon
            for stop in route.stops:
                elapsed += travel_minutes(lat, lon, stop.lat, stop.lon)
                stop.arrival_minute = elapsed
                lat, lon = stop.lat, stop.lon
                elapsed += operation.service_minutes
            route.return_minute = elapsed + travel_minutes(lat, lon, depot.lat, depot.lon)

    plan = Plan(version=1, strategy=strategy if strategy in ("alaav", "nearest") else "alaav",
                routes=list(routes.values()), params={"seed": seed, "lambda": 2.0})
    return plan, delivered
