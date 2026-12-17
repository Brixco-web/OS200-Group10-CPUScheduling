# Owner: Bright Oppong Adu-Gyamfi (224IT02001272) | GitHub: @Brixco-web
import unittest

from models.process import Process
from modules.module3_mlfq_cs import mlfq_schedule


class TestModule3MLFQ(unittest.TestCase):
    """Unit tests verifying hand-worked MLFQ and Context-Switch Cost examples."""

    def test_mlfq_without_cs_cost(self):
        # Hand-worked example:
        # P1: arrival=0, burst=5 -> Q0(0..2), Q1(4..7) => finish=7, TAT=7, WT=2
        # P2: arrival=1, burst=2 -> Q0(2..4)          => finish=4, TAT=3, WT=1
        processes = [
            Process(pid="P1", arrival_time=0, burst_time=5, priority=1),
            Process(pid="P2", arrival_time=1, burst_time=2, priority=1),
        ]
        res = mlfq_schedule(processes, quanta=(2, 4, 8), boost_interval=100, cs_cost=0)

        self.assertEqual(res.timeline, [("P1", 0, 2), ("P2", 2, 4), ("P1", 4, 7)])
        self.assertEqual(res.completion_times["P1"], 7)
        self.assertEqual(res.completion_times["P2"], 4)
        self.assertEqual(res.metrics["avg_waiting_time"], 1.5)
        self.assertEqual(res.metrics["avg_turnaround_time"], 5.0)
        self.assertEqual(res.metrics["context_switches"], 2)

    def test_mlfq_with_cs_cost(self):
        # Same processes with cs_cost=1:
        # P1(0..2) -> CS(2..3) -> P2(3..5) -> CS(5..6) -> P1(6..9)
        processes = [
            Process(pid="P1", arrival_time=0, burst_time=5, priority=1),
            Process(pid="P2", arrival_time=1, burst_time=2, priority=1),
        ]
        res = mlfq_schedule(processes, quanta=(2, 4, 8), boost_interval=100, cs_cost=1)

        self.assertEqual(
            res.timeline,
            [("P1", 0, 2), ("CS", 2, 3), ("P2", 3, 5), ("CS", 5, 6), ("P1", 6, 9)],
        )
        self.assertEqual(res.completion_times["P1"], 9)
        self.assertEqual(res.completion_times["P2"], 5)
        self.assertEqual(res.metrics["cs_time"], 2)
        self.assertEqual(res.metrics["avg_waiting_time"], 3.0)
        self.assertEqual(res.metrics["avg_turnaround_time"], 6.5)


if __name__ == "__main__":
    unittest.main()
