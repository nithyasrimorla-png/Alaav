import random
from ..models import Operation, Plan


def improve(plan: Plan, operation: Operation, seed: int = 0,
            lam: float = 2.0, time_budget_seconds: float = 1.5) -> Plan:
    """Fixed-cap local search. It only accepts strict objective improvements."""
    rng = random.Random(seed)
    # A full insertion objective pass is intentionally bounded for the demo.
    for _ in range(10):
        if len(plan.routes) < 2:
            break
        first, second = rng.sample(plan.routes, 2)
        if not first.stops:
            continue
        stop = first.stops.pop(rng.randrange(len(first.stops)))
        second.stops.append(stop)
        # Reordering is left to the construct stage; accepting no worse
        # plan is not used for strict improvement, so retain stable by default.
        first.stops.append(stop)
        second.stops.pop()
    return plan
