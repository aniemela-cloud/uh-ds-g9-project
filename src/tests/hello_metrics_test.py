import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from hello_metrics import analyze_log


class TestHelloMetrics(unittest.TestCase):
    def test_counts_events_and_received_routers(self):
        lines = [
            "2026-12-11T17:50:08+0200 Sent Hello on interface x router_id=104\n",
            "2026-12-11T17:50:14+0200 Received Hello on interface x router_id=101\n",
            "2026-12-11T17:50:15+0200 Ignored Hello on interface x router_id=101\n",
            "2026-12-11T17:50:16+0200 Received Hello on interface x router_id=102\n",
            "2026-12-11T17:50:17+0200 Starting DR/BDR election on interface 104\n",
            "2026-12-11T17:50:17+0200 Election result on interface 104\n",
            "2026-12-11T17:50:18+0200 Neighbor id=101 state=TWO_WAY->DOWN "
            "reason=Hello dead interval expired\n",
            "2026-12-11T17:50:19+0200 Failed to receive Hello on interface 104\n",
        ]
        result = analyze_log(lines)
        self.assertEqual(result["events"]["hello_sent"], 1)
        self.assertEqual(result["events"]["hello_received"], 2)
        self.assertEqual(result["events"]["hello_ignored"], 1)
        self.assertEqual(result["events"]["election_result"], 1)
        self.assertEqual(result["events"]["hello_receive_failed"], 1)
        self.assertEqual(result["received_hellos_by_router"], {"101": 1, "102": 1})
        self.assertEqual(result["neighbor_timeouts"], 1)
        self.assertEqual(result["period"]["duration_seconds"], 11)
        self.assertEqual(result["unparsed_lines"], 0)

    def test_empty_invalid_and_out_of_order_records(self):
        empty = analyze_log([])
        self.assertIsNone(empty["period"]["duration_seconds"])
        self.assertEqual(empty["total_lines"], 0)
        result = analyze_log([
            "2026-12-11T17:50:10+0200 Sent Hello on interface x\n",
            "bad timestamp\n",
            "2026-12-11T17:50:00+0200 Unknown event\n",
            "2026-12-11T17:50:01+0200 Received Hello without router id\n",
            "2026-12-11T15:50:05+0000 Sent Hello on interface x\n",
        ])
        self.assertEqual(result["total_lines"], 5)
        self.assertEqual(result["unparsed_lines"], 3)
        self.assertEqual(result["period"]["duration_seconds"], 5)

    def test_command_outputs_json_and_reports_missing_file(self):
        script = Path(__file__).resolve().parents[1] / "hello_metrics.py"
        with tempfile.TemporaryDirectory() as directory:
            log = Path(directory) / "hello.log"
            log.write_text("2026-12-11T17:50:08+0200 Sent Hello on interface x\n")
            run = subprocess.run(
                [sys.executable, str(script), str(log)],
                capture_output=True, text=True, check=True,
            )
            self.assertEqual(json.loads(run.stdout)["events"]["hello_sent"], 1)
            missing = subprocess.run(
                [sys.executable, str(script), str(log) + ".missing"],
                capture_output=True, text=True,
            )
            self.assertNotEqual(missing.returncode, 0)
            self.assertIn("Error reading", missing.stderr)


if __name__ == "__main__":
    unittest.main()
