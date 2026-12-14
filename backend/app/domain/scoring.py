from .models import Operation, Report, Score


def normalized_weights(operation: Operation) -> dict[str, float]:
    values = operation.weights
    total = sum(max(0.0, float(v)) for v in values.values())
    if total <= 0:
        return {"exposure": 0.35, "vulnerability": 0.30, "scale": 0.20, "neglect": 0.15}
    return {key: max(0.0, float(values.get(key, 0.0))) / total for key in
            ("exposure", "vulnerability", "scale", "neglect")}


def priority_score(report: Report, operation: Operation, now=None) -> Score:
    feels_like = operation.temp_c - operation.wind_kmh * 0.1
    shelter_factor = {"none": 1.0, "partial": 0.6, "adequate": 0.25}[report.shelter]
    exposure = max(0.0, min(1.0, ((12 - feels_like) / 12) * shelter_factor))
    vulnerability = min(1.0, (report.children + report.elderly + 1.5 * report.medical) / report.headcount)
    scale = min(1.0, report.headcount / 30)
    reported = report.reported_at
    from datetime import datetime
    try:
        reference = now or datetime.now().astimezone()
        reported_dt = datetime.fromisoformat(reported)
        if reference.tzinfo is not None:
            reference = reference.replace(tzinfo=None)
        if reported_dt.tzinfo is not None:
            reported_dt = reported_dt.replace(tzinfo=None)
        waiting = max(0.0, (reference - reported_dt).total_seconds() / 3600)
    except (TypeError, ValueError):
        waiting = 3.0
    neglect = min(1.0, waiting / 6)
    weights = normalized_weights(operation)
    components = {"exposure": exposure, "vulnerability": vulnerability, "scale": scale, "neglect": neglect}
    contributions = {name: 100 * weights[name] * value for name, value in components.items()}
    reasons = []
    if report.shelter != "adequate":
        shelter_text = "No shelter" if report.shelter == "none" else "Partial shelter"
        reasons.append(f"{shelter_text} (+{contributions['exposure']:.1f})")
    vulnerable = report.children + report.elderly + report.medical
    if vulnerable:
        reasons.append(f"{report.children} children and {report.elderly} elderly of {report.headcount} (+{contributions['vulnerability']:.1f})")
    if waiting:
        reasons.append(f"waiting {waiting:.1f} h (+{contributions['neglect']:.1f})")
    total = sum(contributions.values())
    return Score(total, exposure, vulnerability, scale, neglect,
                 contributions["exposure"], contributions["vulnerability"],
                 contributions["scale"], contributions["neglect"], reasons)
