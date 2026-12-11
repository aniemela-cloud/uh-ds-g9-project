import unittest

from election_metrics import ElectionMetrics


class TestElectionMetrics(unittest.TestCase):
    def report(self, events):
        metrics = ElectionMetrics()
        for second, message in events:
            metrics.add_line(f"2026-12-11T17:50:{second:02d}+0200 {message}\n")
        return metrics.report()

    def test_membership_timeout_and_backup_takeover(self):
        endpoint = "10.0.0.4:1234"
        def hello(router, address, dr, bdr):
            return (f"Received Hello on interface {endpoint} from {address}:1234 "
                    f"router_id={router} dead_interval=10 designated_router={dr} "
                    f"backup_designated_router={bdr}")

        def transition(router, state, reason="change"):
            return f"Neighbor id={router} interface=4 ({endpoint}) state={state} reason={reason}"

        def result(dr, bdr):
            return (f"Election result on interface 4 ({endpoint}) "
                    f"designated_router={dr} backup_designated_router={bdr} state=DROTHER")

        events = [
            (0, f"Interface 4 ({endpoint}) state=DOWN->WAITING"),
            (1, hello("101", "10.0.0.1", "10.0.0.3", "10.0.0.1")),
            (1, transition("101", "INIT->TWO_WAY")),
            (1, result("10.0.0.3", "10.0.0.1")),
            (2, hello("101", "10.0.0.1", "10.0.0.3", "10.0.0.1")),
            (3, hello("103", "10.0.0.3", "10.0.0.3", "10.0.0.1")),
            (3, transition("103", "INIT->TWO_WAY")),
            (3, result("10.0.0.3", "10.0.0.1")),
            (4, hello("101", "10.0.0.1", "10.0.0.3", "10.0.0.1")),
            (4, hello("103", "10.0.0.3", "10.0.0.3", "10.0.0.1")),
            (8, transition("103", "TWO_WAY->DOWN", "Hello dead interval expired")),
            (8, result("10.0.0.3", "10.0.0.1")),
            (8, result("10.0.0.1", "10.0.0.4")),
            (9, hello("101", "10.0.0.1", "10.0.0.1", "10.0.0.4")),
        ]
        report = self.report(events)
        convergence = report["election_convergence"]
        self.assertEqual(convergence["sample_count"], 3)
        self.assertEqual(convergence["mean_seconds"], 1)
        self.assertEqual(convergence["samples"][0]["end"], "2026-12-11T17:50:02+02:00")
        self.assertEqual(report["failure_detection"]["mean_seconds"], 4)
        self.assertEqual(report["backup_takeover"]["mean_seconds"], 0)
        self.assertEqual(report["backup_takeover"]["samples"][0]["backup_router"], "10.0.0.1")

    def test_ignored_hello_does_not_reset_failure_timer_or_confirm_agreement(self):
        endpoint = "10.0.0.4:1234"
        hello = (f"Received Hello on interface {endpoint} from 10.0.0.3:1234 "
                 "router_id=103 dead_interval=10 designated_router=10.0.0.3 "
                 "backup_designated_router=10.0.0.1")
        report = self.report([
            (1, hello),
            (1, f"Neighbor id=103 interface=4 ({endpoint}) state=INIT->TWO_WAY reason=hello"),
            (1, f"Election result on interface 4 ({endpoint}) designated_router=10.0.0.3 "
                "backup_designated_router=10.0.0.1 state=DROTHER"),
            (4, hello),
            (4, f"Ignored Hello on interface 4 ({endpoint}) router_id=103 mismatches=area"),
            (5, f"Neighbor id=103 interface=4 ({endpoint}) state=TWO_WAY->DOWN "
                "reason=Hello dead interval expired"),
            (5, f"Election result on interface 4 ({endpoint}) designated_router=10.0.0.4 "
                "backup_designated_router=10.0.0.1 state=DR"),
        ])
        self.assertEqual(report["failure_detection"]["mean_seconds"], 4)
        self.assertEqual(report["election_convergence"]["sample_count"], 0)
        self.assertEqual(report["election_convergence"]["unavailable_count"], 2)
        self.assertEqual(report["backup_takeover"]["sample_count"], 0)
        self.assertEqual(report["backup_takeover"]["unavailable_count"], 1)

    def test_missing_hello_and_restart_do_not_create_samples(self):
        endpoint = "10.0.0.4:1234"
        report = self.report([
            (1, f"Neighbor id=103 interface=4 ({endpoint}) state=TWO_WAY->DOWN "
                "reason=Hello dead interval expired"),
            (2, f"Interface 4 ({endpoint}) state=DOWN->WAITING"),
        ])
        self.assertEqual(report["failure_detection"]["sample_count"], 0)
        self.assertIsNone(report["failure_detection"]["mean_seconds"])
        self.assertEqual(report["failure_detection"]["unavailable_count"], 1)
        self.assertEqual(report["backup_takeover"]["unavailable_count"], 1)
        self.assertEqual(report["election_convergence"]["unavailable_count"], 1)


if __name__ == "__main__":
    unittest.main()
