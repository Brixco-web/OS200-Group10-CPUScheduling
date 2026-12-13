# Owner: Catherin Vidjuro Baka (224IT02001297)
from typing import Dict, List, Optional, Tuple

from models.process import Process, ScheduleResult


def _compute_metrics(
    processes: List[Process],
    timeline: List[Tuple[str, int, int]],
    completion_times: Dict[str, int],
    first_run_times: Dict[str, int],
) -> Dict[str, float]:
    if not processes:
        return {
            "avg_waiting_time": 0.0,
            "avg_turnaround_time": 0.0,
            "avg_response_time": 0.0,
            "cpu_utilization": 0.0,
            "context_switches": 0,
            "total_time": 0,
        }

    total_wt = total_tat = total_rt = 0
    total_burst = sum(p.burst_time for p in processes)
    for p in processes:
        tat = completion_times[p.pid] - p.arrival_time
        wt = tat - p.burst_time
        rt = first_run_times[p.pid] - p.arrival_time
        total_tat += tat
        total_wt += wt
        total_rt += rt

    context_switches = 0
    last_pid: Optional[str] = None
    for label, _, _ in timeline:
        if label not in ("IDLE", "CS"):
            if last_pid is not None and label != last_pid:
                context_switches += 1
            last_pid = label

    total_time = timeline[-1][2] if timeline else 0
    cpu_util = (total_burst / total_time * 100.0) if total_time > 0 else 0.0
    n = len(processes)

    return {
        "avg_waiting_time": round(total_wt / n, 2),
        "avg_turnaround_time": round(total_tat / n, 2),
        "avg_response_time": round(total_rt / n, 2),
        "cpu_utilization": round(cpu_util, 2),
        "context_switches": context_switches,
        "total_time": total_time,
    }


def fcfs_schedule(processes: List[Process]) -> ScheduleResult:
    """First-Come, First-Served (Non-preemptive)."""
    sorted_procs = sorted(processes, key=lambda p: (p.arrival_time, p.pid))
    timeline: List[Tuple[str, int, int]] = []
    completion: Dict[str, int] = {}
    first_run: Dict[str, int] = {}
    t = 0

    for p in sorted_procs:
        if t < p.arrival_time:
            timeline.append(("IDLE", t, p.arrival_time))
            t = p.arrival_time
        first_run[p.pid] = t
        timeline.append((p.pid, t, t + p.burst_time))
        t += p.burst_time
        completion[p.pid] = t

    return ScheduleResult(
        algorithm_name="FCFS",
        timeline=timeline,
        completion_times=completion,
        first_run_times=first_run,
        metrics=_compute_metrics(processes, timeline, completion, first_run),
    )

def sjf_schedule(processes: List[Process]) -> ScheduleResult:
    """Shortest Job First (Non-preemptive)."""
    remaining = list(processes)
    timeline: List[Tuple[str, int, int]] = []
    completion: Dict[str, int] = {}
    first_run: Dict[str, int] = {}
    t = 0

    while remaining:
        available = [p for p in remaining if p.arrival_time <= t]
        if not available:
            next_arrival = min(p.arrival_time for p in remaining)
            timeline.append(("IDLE", t, next_arrival))
            t = next_arrival
            available = [p for p in remaining if p.arrival_time <= t]

        chosen = min(available, key=lambda p: (p.burst_time, p.arrival_time, p.pid))
        remaining.remove(chosen)
        first_run[chosen.pid] = t
        timeline.append((chosen.pid, t, t + chosen.burst_time))
        t += chosen.burst_time
        completion[chosen.pid] = t

    return ScheduleResult(
        algorithm_name="SJF (Non-Preemptive)",
        timeline=timeline,
        completion_times=completion,
        first_run_times=first_run,
        metrics=_compute_metrics(processes, timeline, completion, first_run),
    )

def srtf_schedule(processes: List[Process]) -> ScheduleResult:
    """Shortest Remaining Time First (Preemptive SJF)."""
    if not processes:
        return ScheduleResult(
            algorithm_name="SRTF", metrics=_compute_metrics([], [], {}, {})
        )

    rem_time: Dict[str, int] = {p.pid: p.burst_time for p in processes}
    completion: Dict[str, int] = {}
    first_run: Dict[str, int] = {}
    raw_ticks: List[Tuple[str, int, int]] = []
    t = 0
    finished = 0
    total = len(processes)

    while finished < total:
        available = [p for p in processes if p.arrival_time <= t and rem_time[p.pid] > 0]
        if not available:
            raw_ticks.append(("IDLE", t, t + 1))
            t += 1
            continue

        chosen = min(available, key=lambda p: (rem_time[p.pid], p.arrival_time, p.pid))
        if chosen.pid not in first_run:
            first_run[chosen.pid] = t

        raw_ticks.append((chosen.pid, t, t + 1))
        rem_time[chosen.pid] -= 1
        t += 1
        if rem_time[chosen.pid] == 0:
            completion[chosen.pid] = t
            finished += 1

    timeline: List[Tuple[str, int, int]] = [raw_ticks[0]]
    for label, start, end in raw_ticks[1:]:
        pl, ps, pe = timeline[-1]
        if label == pl and start == pe:
            timeline[-1] = (pl, ps, end)
        else:
            timeline.append((label, start, end))

    return ScheduleResult(
        algorithm_name="SRTF (Preemptive)",
        timeline=timeline,
        completion_times=completion,
        first_run_times=first_run,
        metrics=_compute_metrics(processes, timeline, completion, first_run),
    )

