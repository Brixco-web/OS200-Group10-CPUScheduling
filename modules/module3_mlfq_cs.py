# Owner: Bright Oppong Adu-Gyamfi (224IT02001272) | GitHub: @Brixco-web
from collections import deque
from typing import Dict, List, Optional, Tuple

from models.process import Process, ScheduleResult


def _merge_timeline(raw_ticks: List[Tuple[str, int, int]]) -> List[Tuple[str, int, int]]:
    """Merge consecutive 1-tick segments with the same label into clean Gantt blocks."""
    if not raw_ticks:
        return []
    merged: List[Tuple[str, int, int]] = [raw_ticks[0]]
    for label, start, end in raw_ticks[1:]:
        prev_label, prev_start, prev_end = merged[-1]
        if label == prev_label and start == prev_end:
            merged[-1] = (prev_label, prev_start, end)
        else:
            merged.append((label, start, end))
    return merged


def compute_module3_metrics(
    processes: List[Process],
    timeline: List[Tuple[str, int, int]],
    completion_times: Dict[str, int],
    first_run_times: Dict[str, int],
) -> Dict[str, float]:
    """Calculate standard scheduling metrics including context-switch overhead."""
    if not processes:
        return {
            "avg_waiting_time": 0.0,
            "avg_turnaround_time": 0.0,
            "avg_response_time": 0.0,
            "cpu_utilization": 0.0,
            "context_switches": 0,
            "cs_time": 0,
            "total_time": 0,
        }

    total_wt = 0
    total_tat = 0
    total_rt = 0
    total_burst = sum(p.burst_time for p in processes)

    for p in processes:
        tat = completion_times[p.pid] - p.arrival_time
        wt = tat - p.burst_time
        rt = first_run_times[p.pid] - p.arrival_time
        total_tat += tat
        total_wt += wt
        total_rt += rt

    # Count switches between different real process PIDs
    context_switches = 0
    last_pid: Optional[str] = None
    cs_time = 0
    for label, start, end in timeline:
        if label == "CS":
            cs_time += (end - start)
        elif label != "IDLE":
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
        "cs_time": cs_time,
        "total_time": total_time,
    }


def apply_context_switch_cost(
    result: ScheduleResult,
    processes: List[Process],
    cs_cost: int,
) -> ScheduleResult:
    """
    Insert context-switch overhead ('CS') blocks into any existing ScheduleResult
    whenever the CPU switches from one process to a different process.
    """
    if cs_cost <= 0 or not result.timeline:
        return result

    new_timeline: List[Tuple[str, int, int]] = []
    new_completion: Dict[str, int] = {}
    new_first_run: Dict[str, int] = {}
    shift = 0
    last_pid: Optional[str] = None

    for label, start, end in result.timeline:
        duration = end - start
        if label not in ("IDLE", "CS") and last_pid is not None and label != last_pid:
            cs_start = start + shift
            cs_end = cs_start + cs_cost
            new_timeline.append(("CS", cs_start, cs_end))
            shift += cs_cost

        seg_start = start + shift
        seg_end = seg_start + duration
        new_timeline.append((label, seg_start, seg_end))

        if label not in ("IDLE", "CS"):
            if label not in new_first_run:
                new_first_run[label] = seg_start
            new_completion[label] = seg_end
            last_pid = label

    metrics = compute_module3_metrics(processes, new_timeline, new_completion, new_first_run)
    return ScheduleResult(
        algorithm_name=f"{result.algorithm_name} (CS={cs_cost})",
        timeline=new_timeline,
        completion_times=new_completion,
        first_run_times=new_first_run,
        metrics=metrics,
    )


def mlfq_schedule(
    processes: List[Process],
    quanta: Tuple[int, int, int] = (2, 4, 8),
    boost_interval: int = 20,
    cs_cost: int = 0,
) -> ScheduleResult:
    """
    Multi-Level Feedback Queue (MLFQ) Scheduler with 3 priority queues:
      - Queue 0 (highest): Round Robin with quanta[0]
      - Queue 1 (medium):  Round Robin with quanta[1]
      - Queue 2 (lowest):  Round Robin / FCFS with quanta[2]
    Includes periodic priority boost (aging) to prevent starvation and optional cs_cost.
    """
    if not processes:
        return ScheduleResult(algorithm_name="MLFQ", metrics=compute_module3_metrics([], [], {}, {}))

    proc_map: Dict[str, Process] = {p.pid: p for p in processes}
    remaining: Dict[str, int] = {p.pid: p.burst_time for p in processes}
    queue_level: Dict[str, int] = {p.pid: 0 for p in processes}
    quantum_used: Dict[str, int] = {p.pid: 0 for p in processes}

    arrivals_by_time: Dict[int, List[Process]] = {}
    for p in sorted(processes, key=lambda x: (x.arrival_time, x.pid)):
        arrivals_by_time.setdefault(p.arrival_time, []).append(p)

    queues: List[deque] = [deque(), deque(), deque()]
    raw_ticks: List[Tuple[str, int, int]] = []
    completion_times: Dict[str, int] = {}
    first_run_times: Dict[str, int] = {}

    t = 0
    finished_count = 0
    total_procs = len(processes)
    current_pid: Optional[str] = None
    last_real_pid: Optional[str] = None
    cs_remaining = 0
    pending_next_pid: Optional[str] = None

    while finished_count < total_procs:
        # 1. Enqueue newly arrived processes at time t into Queue 0
        if t in arrivals_by_time:
            for p in arrivals_by_time[t]:
                queue_level[p.pid] = 0
                quantum_used[p.pid] = 0
                queues[0].append(p.pid)

        # 2. Periodic priority boost to prevent starvation
        if boost_interval > 0 and t > 0 and t % boost_interval == 0:
            if current_pid is not None and queue_level[current_pid] > 0:
                queue_level[current_pid] = 0
                quantum_used[current_pid] = 0
            for lvl in (1, 2):
                while queues[lvl]:
                    pid = queues[lvl].popleft()
                    queue_level[pid] = 0
                    quantum_used[pid] = 0
                    queues[0].append(pid)

        # 3. Handle ongoing context-switch overhead ticks
        if cs_remaining > 0:
            raw_ticks.append(("CS", t, t + 1))
            cs_remaining -= 1
            if cs_remaining == 0 and pending_next_pid is not None:
                current_pid = pending_next_pid
                pending_next_pid = None
            t += 1
            continue

        # 4. Preempt if a higher-priority queue now has a waiting process
        if current_pid is not None:
            curr_lvl = queue_level[current_pid]
            higher_waiting = any(len(queues[lvl]) > 0 for lvl in range(curr_lvl))
            if higher_waiting:
                queues[curr_lvl].append(current_pid)
                current_pid = None

        # 5. Select next process if CPU is free
        if current_pid is None:
            chosen_pid: Optional[str] = None
            for lvl in range(3):
                if queues[lvl]:
                    chosen_pid = queues[lvl].popleft()
                    break

            if chosen_pid is None:
                raw_ticks.append(("IDLE", t, t + 1))
                t += 1
                continue

            # Insert context switch if switching from a different process
            if cs_cost > 0 and last_real_pid is not None and chosen_pid != last_real_pid:
                pending_next_pid = chosen_pid
                cs_remaining = cs_cost - 1
                raw_ticks.append(("CS", t, t + 1))
                if cs_remaining == 0:
                    current_pid = pending_next_pid
                    pending_next_pid = None
                t += 1
                continue

            current_pid = chosen_pid

        # 6. Execute current_pid for 1 time unit
        if current_pid not in first_run_times:
            first_run_times[current_pid] = t

        raw_ticks.append((current_pid, t, t + 1))
        last_real_pid = current_pid
        remaining[current_pid] -= 1
        quantum_used[current_pid] += 1
        t += 1

        # 7. Check completion or quantum expiration (demotion)
        if remaining[current_pid] == 0:
            completion_times[current_pid] = t
            finished_count += 1
            current_pid = None
        else:
            lvl = queue_level[current_pid]
            if quantum_used[current_pid] >= quanta[lvl]:
                new_lvl = min(lvl + 1, 2)
                queue_level[current_pid] = new_lvl
                quantum_used[current_pid] = 0
                queues[new_lvl].append(current_pid)
                current_pid = None

    timeline = _merge_timeline(raw_ticks)
    metrics = compute_module3_metrics(processes, timeline, completion_times, first_run_times)
    name = f"MLFQ (q={quanta}, CS={cs_cost})"
    return ScheduleResult(
        algorithm_name=name,
        timeline=timeline,
        completion_times=completion_times,
        first_run_times=first_run_times,
        metrics=metrics,
    )
