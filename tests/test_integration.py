# Owner: Bright Oppong Adu-Gyamfi (224IT02001272) | GitHub: @Brixco-web
import unittest

from modules.module1_basic import fcfs_schedule, sjf_schedule, srtf_schedule
from modules.module2_rr_priority import round_robin_schedule, priority_aging_schedule
from modules.module3_mlfq_cs import apply_context_switch_cost, mlfq_schedule
from utils.input_loader import load_processes
from utils.metrics import format_comparison_table


class TestGroup10Integration(unittest.TestCase):
    """End-to-end integration tests across Modules 1, 2, and 3."""

    def test_all_modules_on_standard_csv(self):
        procs = load_processes("data/test_standard.csv")
        results = [
            fcfs_schedule(procs),
            sjf_schedule(procs),
            srtf_schedule(procs),
            round_robin_schedule(procs, quantum=2),
            priority_aging_schedule(procs, aging_interval=4),
            mlfq_schedule(procs, quanta=(2, 4, 8), boost_interval=20, cs_cost=0),
        ]
        self.assertEqual(len(results), 6)
        table = format_comparison_table(results)
        self.assertIn("FCFS", table)
        self.assertIn("MLFQ", table)

    def test_all_modules_with_cs_cost_on_edge_case(self):
        procs = load_processes("data/test_edge_case.csv")
        fcfs_cs = apply_context_switch_cost(fcfs_schedule(procs), procs, cs_cost=1)
        mlfq_cs = mlfq_schedule(procs, quanta=(2, 4, 8), boost_interval=20, cs_cost=1)
        self.assertEqual(fcfs_cs.timeline[0], ("IDLE", 0, 3))
        self.assertGreater(fcfs_cs.metrics["cs_time"], 0)
        self.assertGreater(mlfq_cs.metrics["cs_time"], 0)


if __name__ == "__main__":
    unittest.main()
