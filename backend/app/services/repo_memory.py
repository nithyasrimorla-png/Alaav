from .repo_base import RepoBase
from ..domain.models import Operation, Report, Depot, Team, Plan


class MemoryRepo(RepoBase):
    def __init__(self) -> None:
        self.operations: dict[str, Operation] = {}
        self._reports: dict[str, list[Report]] = {}
        self._depots: dict[str, list[Depot]] = {}
        self._teams: dict[str, list[Team]] = {}
        self._plans: dict[str, list[Plan]] = {}
        self._audit: dict[str, list[dict]] = {}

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
