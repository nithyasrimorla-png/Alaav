from app.domain.models import Operation, Depot, Team, Report
from app.domain.solver.allocate import allocate
from app.domain.solver.construct import construct
from app.domain.solver.baseline import build_nearest_baseline


def make_report(report_id="r1", headcount=10, lat=28.6139, lon=77.2090):
    return Report(report_id, lat, lon, "Synthetic stop", headcount)


def test_zero_teams_and_reports():
    operation = Operation("op", "Synthetic")
    depot = Depot("d1", "Depot", 28.6139, 77.2090, 100)
    allocated = allocate([], [depot], [], operation)
    plan, delivered = construct(operation, [], [depot], [], allocated)
    assert not plan.routes
    assert delivered == {}


def test_zero_stock():
    operation = Operation("op", "Synthetic")
    report = make_report()
    depot = Depot("d1", "Depot", 28.6139, 77.2090, 0)
    team = Team("t1", "Team", "d1", 20)
    allocated = allocate([report], [depot], [team], operation)
    plan, delivered = construct(operation, [report], [depot], [team], allocated)
    assert delivered[report.id] == 0


def test_unreachable_and_huge_report():
    operation = Operation("op", "Synthetic", shift_minutes=30)
    report = make_report(headcount=500, lat=0.0, lon=0.0)
    depot = Depot("d1", "Depot", 28.6139, 77.2090, 100)
    team = Team("t1", "Team", "d1", 100)
    allocated = allocate([report], [depot], [team], operation)
    plan, delivered = construct(operation, [report], [depot], [team], allocated)
    assert delivered[report.id] == 0
    baseline, baseline_delivered = build_nearest_baseline(operation, [report], [depot], [team], allocated)
    assert baseline_delivered[report.id] == 0
