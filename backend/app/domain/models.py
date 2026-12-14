from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Literal


def utcnow() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class Operation:
    id: str
    name: str
    city: str = "Delhi"
    temp_c: float = 4.0
    wind_kmh: float = 0.0
    shift_minutes: int = 240
    service_minutes: int = 10
    weights: dict[str, float] = field(default_factory=lambda: {
        "exposure": 0.35, "vulnerability": 0.30, "scale": 0.20, "neglect": 0.15
    })
    created_at: str = field(default_factory=utcnow)
    synthetic: bool = True


@dataclass
class Report:
    id: str
    lat: float
    lon: float
    place_name: str
    headcount: int
    children: int = 0
    elderly: int = 0
    medical: int = 0
    shelter: Literal["none", "partial", "adequate"] = "none"
    reported_at: str = field(default_factory=utcnow)
    status: Literal["open", "assigned", "served", "cancelled"] = "open"
    source: Literal["form", "rules", "bedrock", "voice"] = "form"
    confidence: float = 1.0
    raw_text: str = ""
    notes: str = ""

    def validate(self) -> None:
        if not 1 <= self.headcount <= 500:
            raise ValueError("headcount must be between 1 and 500")
        if self.children + self.elderly + self.medical > self.headcount:
            raise ValueError("invalid vulnerable population counts")
        if not -90 <= self.lat <= 90 or not -180 <= self.lon <= 180:
            raise ValueError("invalid coordinates")


@dataclass
class Depot:
    id: str
    name: str
    lat: float
    lon: float
    kit_stock: int


@dataclass
class Team:
    id: str
    name: str
    depot_id: str
    capacity_kits: int
    status: Literal["available", "offline"] = "available"


@dataclass
class Score:
    total: float
    exposure: float
    vulnerability: float
    scale: float
    neglect: float
    exposure_contribution: float
    vulnerability_contribution: float
    scale_contribution: float
    neglect_contribution: float
    reasons: list[str]


@dataclass
class Stop:
    report_id: str
    place_name: str
    lat: float
    lon: float
    kits: int
    arrival_minute: float
    explanation: str
    score: float


@dataclass
class Route:
    team_id: str
    team_name: str
    depot_id: str
    stops: list[Stop] = field(default_factory=list)
    return_minute: float = 0.0


@dataclass
class Metrics:
    priority_weighted_kits: float
    vulnerable_people_covered: float
    kits_delivered: int
    coverage_percent: float
    top_quartile_mean_minutes: float
    top_quartile_max_minutes: float
    total_travel_minutes: float
    unserved_count: int
    per_team_utilization: dict[str, float]

    def as_dict(self) -> dict:
        return vars(self)


@dataclass
class Plan:
    version: int
    strategy: Literal["alaav", "nearest"]
    state: Literal["proposed", "approved", "completed", "superseded"] = "proposed"
    routes: list[Route] = field(default_factory=list)
    unserved_reports: list[dict] = field(default_factory=list)
    metrics: Metrics | None = None
    params: dict = field(default_factory=dict)
    created_at: str = field(default_factory=utcnow)
    approved_by: str | None = None
    approved_at: str | None = None
