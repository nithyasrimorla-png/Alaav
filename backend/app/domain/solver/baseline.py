from ..geo import travel_minutes
from ..models import Depot, Operation, Plan, Report, Route, Stop, Team
from ..scoring import priority_score


def build_nearest_baseline(operation: Operation, reports: list[Report], depots: list[Depot],
                           teams: list[Team], allocated: dict[str, int], seed: int = 0,
                           now=None) -> tuple[Plan, dict[str, int]]:
    depots_by_id = {d.id: d for d in depots}
    remaining_stock = {d.id: d.kit_stock for d in depots}
    remaining_demand = {r.id: r.headcount for r in reports if r.status == "open"}
    delivered = {r.id: 0 for r in reports}
    routes = {}
    team_capacity = {}
    for team in teams:
        if team.status != "available":
            continue
        routes[team.id] = Route(team.id, team.name, team.depot_id)
        team_capacity[team.id] = team.capacity_kits

    while True:
        progress = False
        for team in teams:
            if team.status != "available" or team_capacity[team.id] <= 0:
                continue
            depot = depots_by_id.get(team.depot_id)
            route = routes[team.id]
            if depot is None or remaining_stock[depot.id] <= 0:
                continue
            lat, lon = depot.lat, depot.lon
            if route.stops:
                lat, lon = route.stops[-1].lat, route.stops[-1].lon
            candidates = [r for r in reports if remaining_demand[r.id] > 0]
            if not candidates:
                break
            report = min(candidates, key=lambda r: travel_minutes(lat, lon, r.lat, r.lon))
            elapsed = sum_stops(route, depots_by_id[team.depot_id], operation)
            outbound = travel_minutes(lat, lon, report.lat, report.lon)
            service_end = elapsed + outbound + operation.service_minutes
            return_trip = travel_minutes(report.lat, report.lon, depot.lat, depot.lon)
            if service_end + return_trip > operation.shift_minutes:
                remaining_demand[report.id] = 0
                continue
            kits = min(team_capacity[team.id], remaining_stock[depot.id], remaining_demand[report.id])
            if kits <= 0:
                continue
            team_capacity[team.id] -= kits
            remaining_stock[depot.id] -= kits
            remaining_demand[report.id] -= kits
            delivered[report.id] += kits
            arrival = elapsed + outbound
            score = priority_score(report, operation, now).total
            route.stops.append(Stop(report.id, report.place_name, report.lat, report.lon, kits,
                                    arrival, "Nearest feasible report", score))
            route.return_minute = arrival + operation.service_minutes + return_trip
            progress = True
        if not progress:
            break
    plan = Plan(version=1, strategy="nearest", routes=list(routes.values()), params={"seed": seed, "lambda": 2.0})
    return plan, delivered


def sum_stops(route: Route, depot: Depot, operation: Operation) -> float:
    lat, lon = depot.lat, depot.lon
    elapsed = 0.0
    for stop in route.stops:
        elapsed += travel_minutes(lat, lon, stop.lat, stop.lon) + operation.service_minutes
        lat, lon = stop.lat, stop.lon
    return elapsed
