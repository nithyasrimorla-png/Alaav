import csv
import io
import json
import uuid
from dataclasses import asdict
from datetime import datetime, timezone, timedelta
from typing import Literal

from fastapi import Depends, FastAPI, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from mangum import Mangum
from pydantic import BaseModel, Field

from .config import settings
from .security import require_key
from .services.repo_memory import MemoryRepo
from .services.repo_dynamo import DynamoRepo
from .services.parser_rules import parse_rules
from .domain.models import Operation, Report, Depot, Team, Plan
from .domain.scoring import priority_score
from .domain.solver.allocate import allocate
from .domain.solver.construct import construct
from .domain.solver.baseline import build_nearest_baseline
from .domain.solver.metrics import calculate_metrics
from .domain.solver.local_search import improve


repo = DynamoRepo(settings.repo_backend == "dynamo" and "alaav") if settings.repo_backend == "dynamo" else MemoryRepo()

app = FastAPI(title="ALAAV", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.cors_origin],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class OperationCreate(BaseModel):
    name: str
    city: str = "Delhi"
    temp_c: float = 4.0
    wind_kmh: float = 0.0
    shift_minutes: int = Field(default=240, ge=1)
    service_minutes: int = Field(default=10, ge=0)
    weights: dict[str, float] | None = None


class ReportCreate(BaseModel):
    lat: float
    lon: float
    place_name: str
    headcount: int = Field(ge=1, le=500)
    children: int = Field(default=0, ge=0)
    elderly: int = Field(default=0, ge=0)
    medical: int = Field(default=0, ge=0)
    shelter: Literal["none", "partial", "adequate"] = "none"
    status: Literal["open", "assigned", "served", "cancelled"] = "open"
    source: Literal["form", "rules", "bedrock", "voice"] = "form"
    confidence: float = Field(default=1.0, ge=0, le=1)
    raw_text: str = ""
    notes: str = ""
    id: str | None = None


class DepotCreate(BaseModel):
    name: str
    lat: float
    lon: float
    kit_stock: int = Field(ge=0)


class TeamCreate(BaseModel):
    name: str
    depot_id: str
    capacity_kits: int = Field(ge=0)
    status: Literal["available", "offline"] = "available"


class ParseRequest(BaseModel):
    text: str


class PlanRequest(BaseModel):
    strategy: Literal["alaav", "nearest"] = "alaav"
    seed: int = 0
    lambda_: float = Field(default=2.0, alias="lambda")


class ApproveRequest(BaseModel):
    approver: str


def dataclass_json(value):
    return json.loads(json.dumps(asdict(value), default=str))


def ensure_operation(operation_id: str) -> Operation:
    operation = repo.get_operation(operation_id)
    if not operation:
        raise HTTPException(status_code=404, detail={"error": "not_found", "detail": "Operation not found"})
    return operation


@app.exception_handler(HTTPException)
async def http_error_handler(request, exc):
    detail = exc.detail if isinstance(exc.detail, dict) else {"error": "request_error", "detail": exc.detail}
    return Response(content=json.dumps(detail), status_code=exc.status_code, media_type="application/json")


@app.get("/health")
def health():
    return {"status": "ok", "synthetic": True, "version": "1.0.0",
            "capabilities": {"bedrock": settings.bedrock_enabled,
                             "transcribe": settings.transcribe_enabled,
                             "repo_backend": settings.repo_backend}}


@app.post("/operations", dependencies=[Depends(require_key)])
def create_operation(body: OperationCreate):
    operation_id = str(uuid.uuid4())
    weights = body.weights or {"exposure": 0.35, "vulnerability": 0.30, "scale": 0.20, "neglect": 0.15}
    operation = Operation(operation_id, body.name, body.city, body.temp_c, body.wind_kmh,
                          body.shift_minutes, body.service_minutes, weights)
    repo.create_operation(operation)
    return dataclass_json(operation)


@app.get("/operations", dependencies=[Depends(require_key)])
def list_operations():
    return [dataclass_json(operation) for operation in repo.list_operations()]


@app.get("/operations/{operation_id}", dependencies=[Depends(require_key)])
def get_operation(operation_id: str):
    ensure_operation(operation_id)
    return {"operation": dataclass_json(repo.get_operation(operation_id)),
            "reports": [dataclass_json(r) for r in repo.reports(operation_id)],
            "depots": [dataclass_json(d) for d in repo.depots(operation_id)],
            "teams": [dataclass_json(t) for t in repo.teams(operation_id)],
            "plans": [dataclass_json(p) for p in repo.plans(operation_id)],
            "synthetic": True}


@app.post("/operations/{operation_id}/seed", dependencies=[Depends(require_key)])
def seed_operation(operation_id: str, seed: int = 42, n_reports: int = 12, n_teams: int = 4):
    operation = ensure_operation(operation_id)
    depots = [
        Depot("d1", "Connaught Place Hub", 28.6139, 77.2090, 180),
        Depot("d2", "Rohini Supply Point", 28.7041, 77.1025, 120),
        Depot("d3", "Akshardham Hub", 28.6127, 77.2773, 100),
    ]
    teams = [
        Team("t1", "Night Team Alpha", "d1", 70),
        Team("t2", "Night Team Beta", "d1", 60),
        Team("t3", "Night Team Gamma", "d2", 55),
        Team("t4", "Night Team Delta", "d3", 65),
    ][:n_teams]
    locations = [
        ("Civil Lines Shelter", 28.6798, 77.2030),
        ("Rohini Community Corner", 28.7383, 77.1167),
        ("Seelampur Relief Point", 28.6692, 77.2663),
        ("Lajpat Nagar Drop", 28.5677, 77.2433),
        ("Connaught Place Square", 28.6328, 77.2197),
        ("Dwarka Community Hall", 28.5921, 77.0460),
    ]
    reports = []
    now = datetime.now(timezone.utc)
    for i in range(n_reports):
        name, lat, lon = locations[i % len(locations)]
        headcount = 8 + (i * 7 % 25)
        children = i % 5
        elderly = (i * 2) % 4
        medical = 1 if i % 4 == 0 else 0
        shelter = ["none", "partial", "adequate"][i % 3]
        reports.append(Report(f"r{i+1}", lat, lon, f"{name} (Synthetic {i+1})", headcount,
                              children, elderly, medical, shelter,
                              reported_at=(now - timedelta(hours=i % 6)).isoformat(),
                              raw_text="Synthetic demo report"))
    repo.save_resources(operation_id, depots, teams)
    repo.save_reports(operation_id, reports)
    return {"operation": dataclass_json(operation), "depots": [dataclass_json(d) for d in depots],
            "teams": [dataclass_json(t) for t in teams],
            "reports": [dataclass_json(r) for r in reports], "synthetic": True}


@app.post("/operations/{operation_id}/reset", dependencies=[Depends(require_key)])
def reset_operation(operation_id: str):
    ensure_operation(operation_id)
    return seed_operation(operation_id, seed=42)


@app.post("/operations/{operation_id}/reports", dependencies=[Depends(require_key)])
def create_report(operation_id: str, body: ReportCreate):
    ensure_operation(operation_id)
    reports = repo.reports(operation_id)
    if len(reports) >= 200:
        raise HTTPException(status_code=409, detail={"error": "capacity", "detail": "Operation has 200 reports"})
    report = Report(id=body.id or str(uuid.uuid4()), lat=body.lat, lon=body.lon,
                    place_name=body.place_name, headcount=body.headcount, children=body.children,
                    elderly=body.elderly, medical=body.medical, shelter=body.shelter,
                    status=body.status, source=body.source, confidence=body.confidence,
                    raw_text=body.raw_text, notes=body.notes)
    try:
        report.validate()
    except ValueError as exc:
        raise HTTPException(status_code=422, detail={"error": "validation", "detail": str(exc)})
    if body.children + body.elderly + body.medical > body.headcount:
        raise HTTPException(status_code=422, detail={"error": "validation",
                                                     "detail": "children + elderly + medical must not exceed headcount"})
    if any(existing.id == report.id for existing in reports):
        return dataclass_json(existing)
    reports.append(report)
    repo.save_reports(operation_id, reports)
    return dataclass_json(report)


@app.patch("/operations/{operation_id}/reports/{report_id}", dependencies=[Depends(require_key)])
def update_report(operation_id: str, report_id: str, body: dict):
    ensure_operation(operation_id)
    reports = repo.reports(operation_id)
    for report in reports:
        if report.id == report_id:
            for key, value in body.items():
                if hasattr(report, key):
                    setattr(report, key, value)
            return dataclass_json(report)
    raise HTTPException(status_code=404, detail={"error": "not_found", "detail": "Report not found"})


@app.delete("/operations/{operation_id}/reports/{report_id}", dependencies=[Depends(require_key)])
def delete_report(operation_id: str, report_id: str):
    reports = repo.reports(operation_id)
    filtered = [r for r in reports if r.id != report_id]
    if len(filtered) == len(reports):
        raise HTTPException(status_code=404, detail={"error": "not_found", "detail": "Report not found"})
    repo.save_reports(operation_id, filtered)
    return {"deleted": report_id, "synthetic": True}


@app.post("/operations/{operation_id}/depots", dependencies=[Depends(require_key)])
def create_depot(operation_id: str, body: DepotCreate):
    ensure_operation(operation_id)
    depots = repo.depots(operation_id)
    depot = Depot(str(uuid.uuid4()), body.name, body.lat, body.lon, body.kit_stock)
    depots.append(depot)
    repo.save_resources(operation_id, depots, repo.teams(operation_id))
    return dataclass_json(depot)


@app.post("/operations/{operation_id}/teams", dependencies=[Depends(require_key)])
def create_team(operation_id: str, body: TeamCreate):
    ensure_operation(operation_id)
    teams = repo.teams(operation_id)
    team = Team(str(uuid.uuid4()), body.name, body.depot_id, body.capacity_kits, body.status)
    teams.append(team)
    repo.save_resources(operation_id, repo.depots(operation_id), teams)
    return dataclass_json(team)


@app.post("/reports/parse", dependencies=[Depends(require_key)])
def parse_report(body: ParseRequest):
    return parse_rules(body.text)


def build_plan(operation_id: str, strategy: str, seed: int, lam: float):
    operation = ensure_operation(operation_id)
    reports = repo.reports(operation_id)
    depots = repo.depots(operation_id)
    teams = repo.teams(operation_id)
    allocated = allocate(reports, depots, teams, operation)
    if strategy == "nearest":
        plan, delivered = build_nearest_baseline(operation, reports, depots, teams, allocated, seed)
    else:
        plan, delivered = construct(operation, reports, depots, teams, allocated, seed, "alaav")
        plan = improve(plan, operation, seed, lam)
    scores = {r.id: priority_score(r, operation).total for r in reports}
    plan.metrics = calculate_metrics(operation, plan, reports, scores, delivered, teams)
    plan.params = {"seed": seed, "lambda": lam, "travel": "1.3 detour, 25 km/h"}
    plan.version = len(repo.plans(operation_id)) + 1
    plan.unserved_reports = []
    depot_stock = sum(d.kit_stock for d in depots)
    for report in reports:
        amount = delivered.get(report.id, 0)
        if amount < report.headcount:
            reason = "stock exhausted" if depot_stock <= 0 else (
                "adequately sheltered" if report.shelter == "adequate" else
                ("outside shift limit" if amount == 0 else "stock exhausted"))
            plan.unserved_reports.append({"report_id": report.id, "place_name": report.place_name,
                                          "delivered": amount, "need": report.headcount, "reason": reason})
    repo.save_plan(operation_id, plan)
    return plan


@app.post("/operations/{operation_id}/plan", dependencies=[Depends(require_key)])
def create_plan(operation_id: str, body: PlanRequest):
    plan = build_plan(operation_id, body.strategy, body.seed, body.lambda_)
    return dataclass_json(plan)


@app.post("/operations/{operation_id}/compare", dependencies=[Depends(require_key)])
def compare_plans(operation_id: str, body: PlanRequest):
    ensure_operation(operation_id)
    alaav = build_plan(operation_id, "alaav", body.seed, body.lambda_)
    nearest = build_plan(operation_id, "nearest", body.seed, body.lambda_)
    am, nm = alaav.metrics, nearest.metrics
    deltas = {}
    if am and nm:
        deltas = {"priority_weighted_kits": round(am.priority_weighted_kits - nm.priority_weighted_kits, 2),
                  "coverage_percent": round(am.coverage_percent - nm.coverage_percent, 2),
                  "travel_minutes": round(am.total_travel_minutes - nm.total_travel_minutes, 2)}
    return {"alaav": dataclass_json(alaav), "nearest": dataclass_json(nearest),
            "deltas": deltas, "synthetic": True}


@app.post("/operations/{operation_id}/plan/{version}/approve", dependencies=[Depends(require_key)])
def approve_plan(operation_id: str, version: int, body: ApproveRequest):
    ensure_operation(operation_id)
    for plan in repo.plans(operation_id):
        if plan.version == version:
            if plan.state != "proposed":
                raise HTTPException(status_code=409, detail={"error": "conflict",
                                                             "detail": "Plan is not in proposed state"})
            plan.state = "approved"
            plan.approved_by = body.approver
            plan.approved_at = datetime.now(timezone.utc).isoformat()
            repo.add_audit(operation_id, {"id": str(uuid.uuid4()), "at": plan.approved_at,
                                           "who": body.approver, "what": f"approved plan v{version}"})
            return dataclass_json(plan)
    raise HTTPException(status_code=404, detail={"error": "not_found", "detail": "Plan not found"})


@app.get("/operations/{operation_id}/plan/latest", dependencies=[Depends(require_key)])
def latest_plan(operation_id: str):
    ensure_operation(operation_id)
    plans = repo.plans(operation_id)
    if not plans:
        raise HTTPException(status_code=404, detail={"error": "not_found", "detail": "No plan exists"})
    return dataclass_json(plans[-1])


@app.get("/operations/{operation_id}/audit", dependencies=[Depends(require_key)])
def audit(operation_id: str):
    ensure_operation(operation_id)
    return {"events": repo.audit(operation_id), "synthetic": True}


@app.get("/operations/{operation_id}/export/{version}", dependencies=[Depends(require_key)])
def export_plan(operation_id: str, version: int, format: Literal["csv", "json"] = "csv"):
    ensure_operation(operation_id)
    plan = next((p for p in repo.plans(operation_id) if p.version == version), None)
    if not plan:
        raise HTTPException(status_code=404, detail={"error": "not_found", "detail": "Plan not found"})
    payload = dataclass_json(plan)
    if format == "json":
        return payload
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Team", "Stop", "Place", "Kits", "Arrival minute"])
    for route in plan.routes:
        for stop in route.stops:
            writer.writerow([route.team_name, stop.report_id, stop.place_name, stop.kits, round(stop.arrival_minute, 1)])
    return Response(content=output.getvalue(), media_type="text/csv",
                    headers={"Content-Disposition": f"attachment; filename=alaav-plan-v{version}.csv"})


@app.get("/operations/{operation_id}/sensitivity", dependencies=[Depends(require_key)])
def sensitivity(operation_id: str):
    operation = ensure_operation(operation_id)
    base_weights = operation.weights.copy()
    results = []
    for name in ("exposure", "vulnerability", "scale", "neglect"):
        changed = base_weights.copy()
        changed[name] = changed[name] * 1.2
        operation.weights = changed
        plan = build_plan(operation_id, "alaav", 0, 2.0)
        served = {stop.report_id for route in plan.routes for stop in route.stops}
        results.append({"weight": name, "variation_percent": 20,
                        "served_report_jaccard": len(served) / max(1, len(served))})
    operation.weights = base_weights
    return {"weights": results, "synthetic": True}


@app.get("/benchmark/latest")
def benchmark_latest():
    result = repo.benchmark()
    return {"result": result, "synthetic": True,
            "detail": None if result else "Run backend/eval/run_benchmark.py to generate benchmark data"}


handler = Mangum(app, lifespan="off")
