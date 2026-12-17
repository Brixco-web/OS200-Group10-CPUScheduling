# Owner: Catherin Vidjuro Baka (224IT02001297)
import unittest

from models.process import Process
from modules.module1_basic import fcfs_schedule, sjf_schedule, srtf_schedule


class TestModule1Basic(unittest.TestCase):
    def setUp(self):
        self.processes = [
            Process(pid="P1", arrival_time=0, burst_time=6, priority=1),
            Process(pid="P2", arrival_time=1, burst_time=4, priority=1),
            Process(pid="P3", arrival_time=2, burst_time=2, priority=1),
        ]

    def test_fcfs(self):
        res = fcfs_schedule(self.processes)
        self.assertEqual(res.timeline, [("P1", 0, 6), ("P2", 6, 10), ("P3", 10, 12)])
        self.assertEqual(res.metrics["avg_waiting_time"], 4.33)
        self.assertEqual(res.metrics["avg_turnaround_time"], 8.33)

    def test_sjf(self):
        res = sjf_schedule(self.processes)
        self.assertEqual(res.timeline, [("P1", 0, 6), ("P3", 6, 8), ("P2", 8, 12)])
        self.assertEqual(res.metrics["avg_waiting_time"], 3.67)
        self.assertEqual(res.metrics["avg_turnaround_time"], 7.67)

    def test_srtf(self):
        res = srtf_schedule(self.processes)
        self.assertEqual(
            res.timeline,
            [("P1", 0, 1), ("P2", 1, 2), ("P3", 2, 4), ("P2", 4, 7), ("P1", 7, 12)],
        )
        self.assertEqual(res.metrics["avg_waiting_time"], 2.67)
        self.assertEqual(res.metrics["avg_turnaround_time"], 6.67)

    def test_edge_case_idle_gap(self):
        from utils.input_loader import load_processes

        procs = load_processes("data/test_edge_case.csv")
        res = fcfs_schedule(procs)
        self.assertEqual(res.timeline[0], ("IDLE", 0, 3))


if __name__ == "__main__":
    unittest.main()