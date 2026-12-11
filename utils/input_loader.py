# Owner: Catherin Vidjuro Baka (224IT02001297)
import csv
import json
from pathlib import Path
from typing import List

from models.process import Process


def load_processes(file_path: str) -> List[Process]:
    """Load a list of Process objects from a .csv or .json file."""
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Input file not found: {file_path}")

    ext = path.suffix.lower()
    processes: List[Process] = []

    if ext == ".csv":
        with open(path, mode="r", newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                processes.append(
                    Process(
                        pid=str(row["pid"]).strip(),
                        arrival_time=int(row["arrival_time"]),
                        burst_time=int(row["burst_time"]),
                        priority=int(row.get("priority", 1)),
                    )
                )
    elif ext == ".json":
        with open(path, mode="r", encoding="utf-8") as f:
            data = json.load(f)
            for item in data:
                processes.append(
                    Process(
                        pid=str(item["pid"]).strip(),
                        arrival_time=int(item["arrival_time"]),
                        burst_time=int(item["burst_time"]),
                        priority=int(item.get("priority", 1)),
                    )
                )
    else:
        raise ValueError(f"Unsupported file format '{ext}'. Use .csv or .json.")

    return sorted(processes, key=lambda p: (p.arrival_time, p.pid))