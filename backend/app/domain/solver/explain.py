from ..models import Report, Score


def explain_stop(report: Report, score: Score) -> str:
    selected = "; ".join(score.reasons) if score.reasons else "Priority and feasibility"
    return f"Selected for {score.total:.1f}/100 priority: {selected}"


def unserved_reason(report: Report, delivered: int, depot_stock: int,
                    reachable: bool, sheltered: bool = False) -> str:
    if delivered <= 0:
        if sheltered:
            return "adequately sheltered"
        if depot_stock <= 0:
            return "stock exhausted"
        if not reachable:
            return "outside shift limit"
        return "lower priority than X"
    if delivered < report.headcount:
        if depot_stock <= 0:
            return "stock exhausted"
        return "outside shift limit"
    return ""
