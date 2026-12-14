from ..models import Operation, Plan, Report, Metrics


def calculate_metrics(operation: Operation, plan: Plan, reports: list[Report],
                      scores: dict[str, float], delivered: dict[str, int],
                      teams: list | None = None) -> Metrics:
    report_by_id = {r.id: r for r in reports}
    kits = sum(delivered.values())
    demand = sum(r.headcount for r in reports if r.status == "open")
    priority_weighted = sum(scores[rid] * amount for rid, amount in delivered.items())
    vulnerable = sum(
        min(report_by_id[rid].children + report_by_id[rid].elderly + report_by_id[rid].medical,
            delivered[rid])
        for rid in delivered if rid in report_by_id
    )
    stops = [(team_id, stop) for team_id, route in [(r.team_id, r) for r in plan.routes]
             for stop in route.stops]
    ranked_ids = [rid for rid, _ in sorted(scores.items(), key=lambda item: item[1], reverse=True)]
    top_count = max(1, (len(ranked_ids) + 3) // 4)
    top_times = [next((stop.arrival_minute for team_id, stop in stops if stop.report_id == rid), None)
                 for rid in ranked_ids[:top_count]]
    top_times = [value for value in top_times if value is not None]
    mean_time = sum(top_times) / len(top_times) if top_times else 0.0
    max_time = max(top_times) if top_times else 0.0
    served_count = sum(1 for rid, amount in delivered.items() if amount > 0)
    unserved = len([r for r in reports if r.status == "open" and delivered.get(r.id, 0) == 0])
    team_capacity = {team.id: team.capacity_kits for team in (teams or [])}
    utilization = {route.team_id: (
        sum(stop.kits for stop in route.stops) /
        team_capacity.get(route.team_id, max(1, sum(stop.kits for stop in route.stops)))
    ) for route in plan.routes}
    return Metrics(
        priority_weighted_kits=round(priority_weighted, 2),
        vulnerable_people_covered=int(vulnerable),
        kits_delivered=kits,
        coverage_percent=round(100 * kits / demand, 2) if demand else 0.0,
        top_quartile_mean_minutes=round(mean_time, 2),
        top_quartile_max_minutes=round(max_time, 2),
        total_travel_minutes=round(sum(route.return_minute for route in plan.routes), 2),
        unserved_count=unserved,
        per_team_utilization=utilization,
    )
