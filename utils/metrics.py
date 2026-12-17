# Owner: Virtuous Emmanuel Mensah (224IT02001281)
from typing import List
from models.process import ScheduleResult


def format_comparison_table(results: List[ScheduleResult]) -> str:
    """Format side-by-side comparison metrics for all algorithms."""
    header = (
        f"{'Algorithm':<30} | {'Avg WT':>7} | {'Avg TAT':>7} | "
        f"{'Avg RT':>7} | {'CPU %':>7} | {'CS':>4} | {'Total T':>7}"
    )
    sep = "-" * len(header)
    lines = [sep, header, sep]
    for r in results:
        m = r.metrics
        lines.append(
            f"{r.algorithm_name:<30} | "
            f"{m.get('avg_waiting_time', 0):>7.2f} | "
            f"{m.get('avg_turnaround_time', 0):>7.2f} | "
            f"{m.get('avg_response_time', 0):>7.2f} | "
            f"{m.get('cpu_utilization', 0):>6.2f}% | "
            f"{int(m.get('context_switches', 0)):>4} | "
            f"{int(m.get('total_time', 0)):>7}"
        )
    lines.append(sep)
    return "\n".join(lines)


def find_best_algorithm(results: List[ScheduleResult], metric: str = "avg_waiting_time") -> str:
    """Return the name of the algorithm with the lowest (best) value for the given metric."""
    if not results:
        return "N/A"
    best = min(results, key=lambda r: r.metrics.get(metric, float("inf")))
    return f"{best.algorithm_name} ({metric}={best.metrics.get(metric, 0):.2f})"
