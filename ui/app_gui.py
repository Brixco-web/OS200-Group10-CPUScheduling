# Owner: Bright Oppong Adu-Gyamfi (224IT02001272) | GitHub: @Brixco-web
import csv
import json
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from typing import List

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import matplotlib.patches as mpatches

from models.process import Process, ScheduleResult
from modules.module3_mlfq_cs import apply_context_switch_cost, mlfq_schedule

# Gracefully import Module 1 & Module 2 when merged; fallback keeps GUI runnable standalone
try:
    from utils.input_loader import load_processes
except ImportError:
    load_processes = None

try:
    from modules.module1_basic import fcfs_schedule, sjf_schedule, srtf_schedule
except ImportError:
    fcfs_schedule = sjf_schedule = srtf_schedule = None

try:
    from modules.module2_rr_priority import round_robin_schedule, priority_aging_schedule
except ImportError:
    round_robin_schedule = priority_aging_schedule = None


PID_PALETTE = [
    "#38BDF8",  # Sky blue
    "#34D399",  # Emerald
    "#A78BFA",  # Violet
    "#FBBF24",  # Amber
    "#F472B6",  # Pink
    "#2DD4BF",  # Teal
    "#FB923C",  # Orange
    "#818CF8",  # Indigo
]


def _fallback_load_processes(file_path: str) -> List[Process]:
    """Built-in CSV/JSON loader fallback before Module 1 is merged."""
    path = Path(file_path)
    ext = path.suffix.lower()
    procs: List[Process] = []
    if ext == ".csv":
        with open(path, mode="r", newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                procs.append(
                    Process(
                        pid=str(row["pid"]).strip(),
                        arrival_time=int(row["arrival_time"]),
                        burst_time=int(row["burst_time"]),
                        priority=int(row.get("priority", 1)),
                    )
                )
    elif ext == ".json":
        with open(path, mode="r", encoding="utf-8") as f:
            for item in json.load(f):
                procs.append(
                    Process(
                        pid=str(item["pid"]).strip(),
                        arrival_time=int(item["arrival_time"]),
                        burst_time=int(item["burst_time"]),
                        priority=int(item.get("priority", 1)),
                    )
                )
    else:
        raise ValueError("Unsupported file format. Please select a .csv or .json file.")
    return sorted(procs, key=lambda p: (p.arrival_time, p.pid))


class CPUSchedulerApp:
    """Visual Tkinter + Matplotlib GUI for Group 10 CPU Scheduling Simulator."""

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("OS200 Group 10 — CPU Scheduling Simulator")
        self.root.geometry("1150x740")
        self.root.minsize(640, 480)
        self.root.configure(bg="#0F172A")

        self.processes: List[Process] = [
            Process(pid="P1", arrival_time=0, burst_time=6, priority=2),
            Process(pid="P2", arrival_time=1, burst_time=4, priority=1),
            Process(pid="P3", arrival_time=2, burst_time=2, priority=3),
            Process(pid="P4", arrival_time=4, burst_time=5, priority=2),
        ]
        self.current_file = tk.StringVar(value="Built-in Sample (4 processes)")

        # Live configurable parameters
        self.quantum_var = tk.IntVar(value=2)
        self.aging_var = tk.IntVar(value=4)
        self.mlfq_q0_var = tk.IntVar(value=2)
        self.mlfq_q1_var = tk.IntVar(value=4)
        self.mlfq_q2_var = tk.IntVar(value=8)
        self.boost_var = tk.IntVar(value=20)
        self.cs_cost_var = tk.IntVar(value=0)

        self._build_styles()
        self._build_layout()
        self.run_simulation()

    def _build_styles(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Dark.TFrame", background="#0F172A")
        style.configure("Card.TFrame", background="#1E293B")
        style.configure("Dark.TLabel", background="#0F172A", foreground="#F8FAFC", font=("Segoe UI", 10))
        style.configure("Card.TLabel", background="#1E293B", foreground="#E2E8F0", font=("Segoe UI", 9))
        style.configure("Header.TLabel", background="#0F172A", foreground="#38BDF8", font=("Segoe UI", 15, "bold"))
        style.configure(
            "Treeview",
            background="#1E293B",
            foreground="#F8FAFC",
            fieldbackground="#1E293B",
            rowheight=26,
            font=("Consolas", 9),
        )
        style.configure(
            "Treeview.Heading",
            background="#334155",
            foreground="#38BDF8",
            font=("Segoe UI", 9, "bold"),
        )

    def _build_layout(self):
        # Outer scrollable container (vertical + horizontal scrollbars)
        outer = ttk.Frame(self.root, style="Dark.TFrame")
        outer.pack(fill=tk.BOTH, expand=True)

        v_scroll = ttk.Scrollbar(outer, orient=tk.VERTICAL)
        v_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        h_scroll = ttk.Scrollbar(outer, orient=tk.HORIZONTAL)
        h_scroll.pack(side=tk.BOTTOM, fill=tk.X)

        self.scroll_canvas = tk.Canvas(
            outer,
            bg="#0F172A",
            highlightthickness=0,
            yscrollcommand=v_scroll.set,
            xscrollcommand=h_scroll.set,
        )
        self.scroll_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        v_scroll.config(command=self.scroll_canvas.yview)
        h_scroll.config(command=self.scroll_canvas.xview)

        self.content_frame = ttk.Frame(self.scroll_canvas, style="Dark.TFrame")
        self._canvas_win = self.scroll_canvas.create_window((0, 0), window=self.content_frame, anchor="nw")

        def _on_frame_configure(_event):
            self.scroll_canvas.configure(scrollregion=self.scroll_canvas.bbox("all"))

        def _on_canvas_configure(event):
            # Keep content at least as wide as the window, or minimum 980px for clean charts
            min_width = max(event.width, 980)
            self.scroll_canvas.itemconfigure(self._canvas_win, width=min_width)

        def _on_mousewheel(event):
            self.scroll_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

        self.content_frame.bind("<Configure>", _on_frame_configure)
        self.scroll_canvas.bind("<Configure>", _on_canvas_configure)
        self.root.bind_all("<MouseWheel>", _on_mousewheel)

        # Top Title Bar
        top_bar = ttk.Frame(self.content_frame, style="Dark.TFrame", padding=(14, 10))
        top_bar.pack(fill=tk.X)
        ttk.Label(
            top_bar,
            text="OS200 Group 10 — CPU Scheduling Simulator (Modules 1, 2 & 3)",
            style="Header.TLabel",
        ).pack(side=tk.LEFT)
        ttk.Label(
            top_bar,
            textvariable=self.current_file,
            style="Dark.TLabel",
        ).pack(side=tk.RIGHT)

        # Control Panel (2 tidy rows so nothing clips on smaller screens)
        ctrl = ttk.Frame(self.content_frame, style="Card.TFrame", padding=10)
        ctrl.pack(fill=tk.X, padx=14, pady=(0, 8))

        row1 = ttk.Frame(ctrl, style="Card.TFrame")
        row1.pack(fill=tk.X, pady=(0, 6))
        row2 = ttk.Frame(ctrl, style="Card.TFrame")
        row2.pack(fill=tk.X)

        btn_load = tk.Button(
            row1,
            text="Load CSV / JSON",
            command=self.on_load_file,
            bg="#0284C7",
            fg="white",
            font=("Segoe UI", 9, "bold"),
            relief=tk.FLAT,
            padx=10,
            pady=4,
            cursor="hand2",
        )
        btn_load.pack(side=tk.LEFT, padx=(0, 14))

        row1_params = [
            ("RR Quantum:", self.quantum_var),
            ("Aging Int:", self.aging_var),
            ("CS Cost:", self.cs_cost_var),
        ]
        for label_text, var in row1_params:
            ttk.Label(row1, text=label_text, style="Card.TLabel").pack(side=tk.LEFT, padx=(6, 2))
            sb = tk.Spinbox(
                row1,
                from_=0 if "CS" in label_text else 1,
                to=50,
                width=5,
                textvariable=var,
                bg="#0F172A",
                fg="#F8FAFC",
                buttonbackground="#334155",
                relief=tk.FLAT,
                font=("Consolas", 9),
            )
            sb.pack(side=tk.LEFT, padx=(0, 10))

        btn_run = tk.Button(
            row1,
            text="Run & Compare",
            command=self.run_simulation,
            bg="#10B981",
            fg="white",
            font=("Segoe UI", 9, "bold"),
            relief=tk.FLAT,
            padx=14,
            pady=4,
            cursor="hand2",
        )
        btn_run.pack(side=tk.RIGHT)

        row2_params = [
            ("MLFQ Q0:", self.mlfq_q0_var),
            ("MLFQ Q1:", self.mlfq_q1_var),
            ("MLFQ Q2:", self.mlfq_q2_var),
            ("Boost Interval:", self.boost_var),
        ]
        for label_text, var in row2_params:
            ttk.Label(row2, text=label_text, style="Card.TLabel").pack(side=tk.LEFT, padx=(6, 2))
            sb = tk.Spinbox(
                row2,
                from_=0 if "Boost" in label_text else 1,
                to=100,
                width=5,
                textvariable=var,
                bg="#0F172A",
                fg="#F8FAFC",
                buttonbackground="#334155",
                relief=tk.FLAT,
                font=("Consolas", 9),
            )
            sb.pack(side=tk.LEFT, padx=(0, 10))

        # Matplotlib Figure (Gantt Chart + Comparison Bar Chart)
        chart_frame = ttk.Frame(self.content_frame, style="Card.TFrame", padding=6)
        chart_frame.pack(fill=tk.BOTH, expand=True, padx=14, pady=(0, 8))

        self.fig = Figure(figsize=(10.5, 5.4), dpi=100, facecolor="#1E293B")
        self.ax_gantt = self.fig.add_subplot(2, 1, 1)
        self.ax_bar = self.fig.add_subplot(2, 1, 2)
        self.fig.subplots_adjust(hspace=0.48, left=0.18, right=0.97, top=0.91, bottom=0.12)

        self.canvas = FigureCanvasTkAgg(self.fig, master=chart_frame)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

        # Comparison Metrics Table
        table_frame = ttk.Frame(self.content_frame, style="Card.TFrame", padding=6)
        table_frame.pack(fill=tk.X, padx=14, pady=(0, 12))

        cols = ("Algorithm", "Avg WT", "Avg TAT", "Avg RT", "CPU %", "Context Switches", "Total Time")
        self.tree = ttk.Treeview(table_frame, columns=cols, show="headings", height=6)
        for col in cols:
            self.tree.heading(col, text=col)
            width = 210 if col == "Algorithm" else 110
            self.tree.column(col, width=width, anchor=tk.W if col == "Algorithm" else tk.CENTER)
        self.tree.pack(fill=tk.X)

    def on_load_file(self):
        path = filedialog.askopenfilename(
            title="Select Process Input File",
            filetypes=[("CSV or JSON", "*.csv *.json"), ("All files", "*.*")],
        )
        if not path:
            return
        try:
            loader = load_processes if load_processes is not None else _fallback_load_processes
            self.processes = loader(path)
            self.current_file.set(f"Loaded: {Path(path).name} ({len(self.processes)} processes)")
            self.run_simulation()
        except Exception as exc:
            messagebox.showerror("Load Error", f"Could not load file:\n{exc}")

    def run_simulation(self):
        try:
            q = max(1, int(self.quantum_var.get()))
            aging = max(0, int(self.aging_var.get()))
            quanta = (
                max(1, int(self.mlfq_q0_var.get())),
                max(1, int(self.mlfq_q1_var.get())),
                max(1, int(self.mlfq_q2_var.get())),
            )
            boost = max(0, int(self.boost_var.get()))
            cs_cost = max(0, int(self.cs_cost_var.get()))
        except ValueError:
            messagebox.showerror("Input Error", "All parameters must be valid integers.")
            return

        results: List[ScheduleResult] = []

        # Module 1 algorithms
        if fcfs_schedule is not None:
            results.append(apply_context_switch_cost(fcfs_schedule(self.processes), self.processes, cs_cost))
            results.append(apply_context_switch_cost(sjf_schedule(self.processes), self.processes, cs_cost))
            results.append(apply_context_switch_cost(srtf_schedule(self.processes), self.processes, cs_cost))

        # Module 2 algorithms
        if round_robin_schedule is not None:
            results.append(
                apply_context_switch_cost(round_robin_schedule(self.processes, quantum=q), self.processes, cs_cost)
            )
            results.append(
                apply_context_switch_cost(
                    priority_aging_schedule(self.processes, aging_interval=aging), self.processes, cs_cost
                )
            )

        # Module 3 algorithm (always available)
        results.append(mlfq_schedule(self.processes, quanta=quanta, boost_interval=boost, cs_cost=cs_cost))

        self._update_table(results)
        self._draw_charts(results)

    def _update_table(self, results: List[ScheduleResult]):
        for row in self.tree.get_children():
            self.tree.delete(row)
        for r in results:
            m = r.metrics
            self.tree.insert(
                "",
                tk.END,
                values=(
                    r.algorithm_name,
                    f"{m.get('avg_waiting_time', 0):.2f}",
                    f"{m.get('avg_turnaround_time', 0):.2f}",
                    f"{m.get('avg_response_time', 0):.2f}",
                    f"{m.get('cpu_utilization', 0):.2f}%",
                    int(m.get("context_switches", 0)),
                    int(m.get("total_time", 0)),
                ),
            )

    def _draw_charts(self, results: List[ScheduleResult]):
        self.ax_gantt.clear()
        self.ax_bar.clear()

        # Assign consistent color per PID
        pids = sorted({p.pid for p in self.processes})
        color_map = {pid: PID_PALETTE[i % len(PID_PALETTE)] for i, pid in enumerate(pids)}
        color_map["CS"] = "#EF4444"    # Red for context-switch overhead
        color_map["IDLE"] = "#475569"  # Slate gray for idle CPU

        # 1. Gantt Chart
        self.ax_gantt.set_facecolor("#0F172A")
        y_labels = [r.algorithm_name for r in results]
        for idx, res in enumerate(results):
            for label, start, end in res.timeline:
                width = end - start
                if width <= 0:
                    continue
                self.ax_gantt.barh(
                    idx,
                    width,
                    left=start,
                    height=0.58,
                    color=color_map.get(label, "#94A3B8"),
                    edgecolor="#0F172A",
                    linewidth=0.8,
                )
                if width >= 1:
                    self.ax_gantt.text(
                        start + width / 2,
                        idx,
                        label,
                        ha="center",
                        va="center",
                        color="#0F172A" if label not in ("CS", "IDLE") else "#F8FAFC",
                        fontsize=7.5,
                        fontweight="bold",
                    )

        self.ax_gantt.set_yticks(range(len(y_labels)))
        self.ax_gantt.set_yticklabels(y_labels, color="#E2E8F0", fontsize=8.5)
        self.ax_gantt.invert_yaxis()
        self.ax_gantt.set_xlabel("Time Units", color="#CBD5E1", fontsize=8.5)
        self.ax_gantt.set_title("CPU Scheduling Gantt Chart", color="#F8FAFC", fontsize=10.5, fontweight="bold")
        self.ax_gantt.tick_params(colors="#CBD5E1", labelsize=8)

        patches = [mpatches.Patch(color=color_map[pid], label=pid) for pid in pids]
        patches.append(mpatches.Patch(color=color_map["CS"], label="CS (Overhead)"))
        patches.append(mpatches.Patch(color=color_map["IDLE"], label="IDLE"))
        self.ax_gantt.legend(
            handles=patches,
            loc="upper right",
            ncol=len(patches),
            fontsize=7.5,
            facecolor="#1E293B",
            edgecolor="#334155",
            labelcolor="#F8FAFC",
        )

        # 2. Comparison Bar Chart (Avg WT vs Avg TAT)
        self.ax_bar.set_facecolor("#0F172A")
        names = [r.algorithm_name.split(" (")[0] for r in results]
        wts = [r.metrics.get("avg_waiting_time", 0) for r in results]
        tats = [r.metrics.get("avg_turnaround_time", 0) for r in results]

        x = list(range(len(names)))
        bar_w = 0.35
        self.ax_bar.bar([i - bar_w / 2 for i in x], wts, width=bar_w, label="Avg Waiting Time", color="#38BDF8")
        self.ax_bar.bar([i + bar_w / 2 for i in x], tats, width=bar_w, label="Avg Turnaround Time", color="#A78BFA")

        self.ax_bar.set_xticks(x)
        self.ax_bar.set_xticklabels(names, color="#E2E8F0", fontsize=8.5)
        self.ax_bar.set_ylabel("Time Units", color="#CBD5E1", fontsize=8.5)
        self.ax_bar.set_title("Algorithm Performance Comparison", color="#F8FAFC", fontsize=10.5, fontweight="bold")
        self.ax_bar.tick_params(colors="#CBD5E1", labelsize=8)
        self.ax_bar.legend(facecolor="#1E293B", edgecolor="#334155", labelcolor="#F8FAFC", fontsize=8)

        self.canvas.draw()
