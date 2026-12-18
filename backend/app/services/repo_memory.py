import json
import os
from pathlib import Path

from .repo_base import RepoBase
from ..domain.models import Operation, Report, Depot, Team, Plan


class MemoryRepo(RepoBase):
    DEFAULT_BENCHMARK_PATH = Path(__file__).resolve().parents[2] / "data" / "benchmark_latest.json"

    def __init__(self, benchmark_path: str | Path | None = None) -> None:
        self.operations: dict[str, Operation] = {}
        self._reports: dict[str, list[Report]] = {}
        self._depots: dict[str, list[Depot]] = {}
        self._teams: dict[str, list[Team]] = {}
        self._plans: dict[str, list[Plan]] = {}
        self._audit: dict[str, list[dict]] = {}
        self._benchmark_path = Path(
            benchmark_path or os.getenv("BENCHMARK_PATH", self.DEFAULT_BENCHMARK_PATH)
        )

    def list_operations(self): return list(self.operations.values())
    def create_operation(self, operation):
        self.operations[operation.id] = operation
        self._reports.setdefault(operation.id, [])
        self._depots.setdefault(operation.id, [])
        self._teams.setdefault(operation.id, [])
        self._plans.setdefault(operation.id, [])
        self._audit.setdefault(operation.id, [])
        return operation
    def get_operation(self, operation_id): return self.operations.get(operation_id)
    def save_reports(self, operation_id, reports): self._reports[operation_id] = reports
    def reports(self, operation_id): return self._reports.get(operation_id, [])
    def save_resources(self, operation_id, depots, teams):
        self._depots[operation_id] = depots
        self._teams[operation_id] = teams
    def depots(self, operation_id): return self._depots.get(operation_id, [])
    def teams(self, operation_id): return self._teams.get(operation_id, [])
    def save_plan(self, operation_id, plan):
        for existing in self._plans.setdefault(operation_id, []):
            if existing.state == "proposed":
                existing.state = "superseded"
        self._plans[operation_id].append(plan)
    def plans(self, operation_id): return self._plans.get(operation_id, [])
    def add_audit(self, operation_id, event): self._audit.setdefault(operation_id, []).append(event)
    def audit(self, operation_id): return self._audit.get(operation_id, [])
    def save_benchmark(self, result):
        self._benchmark_path.parent.mkdir(parents=True, exist_ok=True)
        temporary_path = self._benchmark_path.with_suffix(".tmp")
        temporary_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
        temporary_path.replace(self._benchmark_path)
    def benchmark(self):
        if not self._benchmark_path.exists():
            return None
        return json.loads(self._benchmark_path.read_text(encoding="utf-8"))
