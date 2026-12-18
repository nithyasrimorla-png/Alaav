"""CLI benchmark entry point. No AWS imports are required."""
import argparse
import json
import statistics

from app.domain.scoring import priority_score
from app.domain.solver.allocate import allocate
from app.domain.solver.construct import construct
from app.domain.solver.baseline import build_nearest_baseline
from app.domain.solver.metrics import calculate_metrics
from app.services.repo_memory import MemoryRepo
from eval.generator import generate


def run(seeds: list[int]) -> dict:
    rows = []
    for seed in seeds:
        operation, depots, teams, reports, now = generate(seed)
        allocated = allocate(reports, depots, teams, operation, now)
        alaav, delivered = construct(operation, reports, depots, teams, allocated, seed, "alaav", now)
        nearest, nearest_delivered = build_nearest_baseline(operation, reports, depots, teams, allocated, seed, now)
        scores = {r.id: priority_score(r, operation, now).total for r in reports}
        a_metrics = calculate_metrics(operation, alaav, reports, scores, delivered, teams)
        n_metrics = calculate_metrics(operation, nearest, reports, scores, nearest_delivered, teams)
        improved = a_metrics.priority_weighted_kits - n_metrics.priority_weighted_kits
        rows.append({"seed": seed, "alaav": a_metrics.priority_weighted_kits,
                     "nearest": n_metrics.priority_weighted_kits, "improvement": improved,
                     "alaav_travel": a_metrics.total_travel_minutes,
                     "nearest_travel": n_metrics.total_travel_minutes,
                     "alaav_wins": improved > 0})
    improvements = [row["improvement"] for row in rows]
    wins = sum(row["alaav_wins"] for row in rows)
    mean = statistics.mean(improvements) if improvements else 0.0
    stdev = statistics.stdev(improvements) if len(improvements) > 1 else 0.0
    ci95 = 1.96 * stdev / (len(improvements) ** 0.5) if improvements else 0.0
    return {"seeds": seeds, "mean_improvement": round(mean, 2),
            "ci95": round(ci95, 2), "win_rate": round(wins / len(rows), 3) if rows else 0,
            "rows": rows, "synthetic": True}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--quick", action="store_true")
    args = parser.parse_args()
    seeds = list(range(10)) if args.quick else list(range(1000, 1050))
    result = run(seeds)
    MemoryRepo().save_benchmark(result)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
