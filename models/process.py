from dataclasses import dataclass, field
from typing import List, Tuple, Dict


@dataclass
class Process:
    """Represents a single process loaded from CSV/JSON input."""
    pid: str
    arrival_time: int
    burst_time: int
    priority: int = 1


@dataclass
class ScheduleResult:
    """Standard output returned by every scheduling algorithm across all 3 modules."""
    algorithm_name: str
    timeline: List[Tuple[str, int, int]] = field(default_factory=list)
    completion_times: Dict[str, int] = field(default_factory=dict)
    first_run_times: Dict[str, int] = field(default_factory=dict)
    metrics: Dict[str, float] = field(default_factory=dict)
