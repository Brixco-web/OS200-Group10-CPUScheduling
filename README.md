# OS200 CPU Scheduling Simulator (Group 10)

A visual Python (`tkinter` + `matplotlib`) simulator comparing classic CPU scheduling algorithms across three modules with live parameter controls, color-coded Gantt charts, bar charts, and a comparison metrics table.

## Team & Module Ownership
- **Module 1 (FCFS, SJF, SRTF + CSV/JSON Input Loader):** Catherine Vidjuro Baka (`224IT02001297`) — `@Catherine800`
- **Module 2 (Round Robin, Priority with Aging + Metrics Table):** Virtuous Emmanuel Mensah (`224IT02001281`) — `@1realvirtuous`
- **Module 3 (MLFQ, Context-Switch Cost + Visual GUI):** Bright Oppong Adu-Gyamfi (`224IT02001272`) — `@Brixco-web`

## Setup & Run
```bash
pip install -r requirements.txt
python main.py
```

## Run All Unit & Integration Tests
```bash
python -m unittest discover -s tests -t .
```

## Sample Datasets (`data/`)
- `data/test_standard.csv` — Normal mixed workload (highlights FCFS convoy effect).
- `data/test_priority_burst.json` — JSON workload with varied priorities and burst lengths.
- `data/test_edge_case.csv` — Tricky edge case with idle CPU start (`t=0..3`), simultaneous arrivals, and a mid-run idle gap.
