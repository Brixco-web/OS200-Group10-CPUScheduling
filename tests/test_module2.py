# Owner: Virtuous Emmanuel Mensah (224IT02001281)
import unittest

from models.process import Process
from modules.module2_rr_priority import round_robin_schedule, priority_aging_schedule
from utils.metrics import find_best_algorithm


class TestModule2RRPriority(unittest.TestCase):
    def test_round_robin_q2(self):
        # Hand-worked class example: P1(0,6), P2(1,4), P3(2,2) with quantum=2
        processes = [
            Process(pid="P1", arrival_time=0, burst_time=6, priority=1),
            Process(pid="P2", arrival_time=1, burst_time=4, priority=1),
            Process(pid="P3", arrival_time=2, burst_time=2, priority=1),
        ]
        res = round_robin_schedule(processes, quantum=2)
        self.assertEqual(
            res.timeline,
            [("P1", 0, 2), ("P2", 2, 4), ("P3", 4, 6), ("P1", 6, 8), ("P2", 8, 10), ("P1", 10, 12)],
        )
        self.assertEqual(res.metrics["avg_waiting_time"], 4.33)
        self.assertEqual(res.metrics["avg_turnaround_time"], 8.33)
        self.assertEqual(res.metrics["context_switches"], 5)

    def test_priority_aging_prevents_starvation(self):
        processes = [
            Process(pid="P1", arrival_time=0, burst_time=5, priority=1),
            Process(pid="P2", arrival_time=0, burst_time=2, priority=5),
        ]
        res = priority_aging_schedule(processes, aging_interval=4)
        self.assertEqual(res.completion_times["P1"], 5)
        self.assertEqual(res.completion_times["P2"], 7)

    def test_best_algorithm_helper(self):
        p = [Process(pid="P1", arrival_time=0, burst_time=4, priority=1)]
        r1 = round_robin_schedule(p, quantum=2)
        r2 = priority_aging_schedule(p, aging_interval=4)
        best = find_best_algorithm([r1, r2])
        self.assertIn("avg_waiting_time=0.00", best)


if __name__ == "__main__":
    unittest.main()
