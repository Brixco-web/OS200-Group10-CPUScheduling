# Owner: Virtuous Emmanuel Mensah (224IT02001281)
from collections import deque
from typing import Dict, List, Optional, Tuple

from models.process import Process, ScheduleResult


def _compute_metrics(
    processes: List[Process],
    timeline: List[Tuple[str, int, int]],
    completion_times: Dict[str, int],
    first_run_times: Dict[str, int],
) -> Dict[str, float]:
    """Compute standard CPU scheduling metrics for Module 2 algorithms."""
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


def round_robin_schedule(processes: List[Process], quantum: int = 2) -> ScheduleResult:
    """Round Robin scheduling with configurable time quantum."""
    if quantum <= 0:
        raise ValueError("Time quantum must be greater than 0.")
    if not processes:
        return ScheduleResult(
            algorithm_name=f"Round Robin (q={quantum})",
            metrics=_compute_metrics([], [], {}, {}),
        )

    sorted_procs = sorted(processes, key=lambda p: (p.arrival_time, p.pid))
    rem_time: Dict[str, int] = {p.pid: p.burst_time for p in sorted_procs}
    completion: Dict[str, int] = {}
    first_run: Dict[str, int] = {}
    timeline: List[Tuple[str, int, int]] = []

    ready: deque = deque()
    idx = 0
    n = len(sorted_procs)
    t = 0

    while idx < n or ready:
        # Handle idle CPU gap when no process has arrived yet
        if not ready and idx < n and t < sorted_procs[idx].arrival_time:
            timeline.append(("IDLE", t, sorted_procs[idx].arrival_time))
            t = sorted_procs[idx].arrival_time

        while idx < n and sorted_procs[idx].arrival_time <= t:
            ready.append(sorted_procs[idx])
            idx += 1

        proc = ready.popleft()
        if proc.pid not in first_run:
            first_run[proc.pid] = t

        run_len = min(quantum, rem_time[proc.pid])
        timeline.append((proc.pid, t, t + run_len))
        t += run_len
        rem_time[proc.pid] -= run_len

        # Enqueue any processes that arrived while proc was running
        while idx < n and sorted_procs[idx].arrival_time <= t:
            ready.append(sorted_procs[idx])
            idx += 1

        if rem_time[proc.pid] > 0:
            ready.append(proc)
        else:
            completion[proc.pid] = t

    return ScheduleResult(
        algorithm_name=f"Round Robin (q={quantum})",
        timeline=timeline,
        completion_times=completion,
        first_run_times=first_run,
        metrics=_compute_metrics(processes, timeline, completion, first_run),
    )


def priority_aging_schedule(processes: List[Process], aging_interval: int = 4) -> ScheduleResult:
    """
    Preemptive Priority Scheduling with Aging (lower priority number = higher priority).
    Every 'aging_interval' ticks a process waits, its priority improves by 1 to prevent starvation.
    """
    if not processes:
        return ScheduleResult(
            algorithm_name=f"Priority + Aging (age={aging_interval})",
            metrics=_compute_metrics([], [], {}, {}),
        )

    rem_time: Dict[str, int] = {p.pid: p.burst_time for p in processes}
    eff_prio: Dict[str, int] = {p.pid: p.priority for p in processes}
    wait_ticks: Dict[str, int] = {p.pid: 0 for p in processes}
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

        chosen = min(available, key=lambda p: (eff_prio[p.pid], p.arrival_time, p.pid))
        if chosen.pid not in first_run:
            first_run[chosen.pid] = t

        raw_ticks.append((chosen.pid, t, t + 1))
        rem_time[chosen.pid] -= 1

        # Age every waiting process so low-priority tasks never starve
        for p in available:
            if p.pid != chosen.pid:
                wait_ticks[p.pid] += 1
                if aging_interval > 0 and wait_ticks[p.pid] % aging_interval == 0:
                    eff_prio[p.pid] = max(0, eff_prio[p.pid] - 1)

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
        algorithm_name=f"Priority + Aging (age={aging_interval})",
        timeline=timeline,
        completion_times=completion,
        first_run_times=first_run,
        metrics=_compute_metrics(processes, timeline, completion, first_run),
    )
