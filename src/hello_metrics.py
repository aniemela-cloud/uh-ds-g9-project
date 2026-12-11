import argparse
import json
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Iterable

from election_metrics import ElectionMetrics


DEFAULT_LOG = Path(__file__).resolve().parents[1] / "logs" / "hello.log"

EVENT_PREFIXES = {
    "Sent Hello ": "hello_sent",
    "Received Hello ": "hello_received",
    "Ignored Hello ": "hello_ignored",
    "Failed to send Hello ": "hello_send_failed",
    "Failed to receive Hello ": "hello_receive_failed",
    "Created neighbor ": "neighbor_created",
    "Updated neighbor ": "neighbor_updated",
    "Neighbor ": "neighbor_state_change",
    "Interface ": "interface_state_change",
    "Starting DR/BDR election ": "election_started",
    "Election result ": "election_result",
    "Election failed ": "election_failed",
}


def analyze_log(lines: Iterable[str]) -> dict:
    counts = dict.fromkeys(EVENT_PREFIXES.values(), 0)
    election_metrics = ElectionMetrics()
    received_by_router = Counter()
    neighbor_timeouts = 0
    unparsed_lines = 0
    total_lines = 0
    first = None
    last = None

    for line in lines:
        election_metrics.add_line(line)
        total_lines += 1
        parts = line.rstrip("\r\n").split(" ", 1)
        if len(parts) != 2:
            unparsed_lines += 1
            continue
        try:
            timestamp = datetime.strptime(parts[0], "%Y-%m-%dT%H:%M:%S%z")
        except ValueError:
            unparsed_lines += 1
            continue

        message = parts[1]
        event = next(
            (name for prefix, name in EVENT_PREFIXES.items() if message.startswith(prefix)),
            None,
        )
        router = re.search(r"(?:^| )router_id=(\S+)", message)
        if event is None or (event == "hello_received" and router is None):
            unparsed_lines += 1
            continue

        first = timestamp if first is None or timestamp < first else first
        last = timestamp if last is None or timestamp > last else last
        counts[event] += 1
        if event == "hello_received" and router is not None:
            received_by_router[router.group(1)] += 1
        if event == "neighbor_state_change" and "reason=Hello dead interval expired" in message:
            neighbor_timeouts += 1

    return {
        "period": {
            "first_event": first.isoformat() if first else None,
            "last_event": last.isoformat() if last else None,
            "duration_seconds": (last - first).total_seconds() if first and last else None,
        },
        "total_lines": total_lines,
        "unparsed_lines": unparsed_lines,
        "events": counts,
        "received_hellos_by_router": dict(sorted(received_by_router.items())),
        "neighbor_timeouts": neighbor_timeouts,
        "election_performance": election_metrics.report(),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Convert a Hello log into JSON metrics.")
    parser.add_argument("log", nargs="?", type=Path, default=DEFAULT_LOG, help="log file to read")
    args = parser.parse_args()
    try:
        with args.log.open(encoding="utf-8") as log:
            metrics = analyze_log(log)
    except (OSError, UnicodeError) as error:
        parser.exit(1, f"Error reading {args.log}: {error}\n")
    json.dump(metrics, sys.stdout, indent=2)
    print()


if __name__ == "__main__":
    main()
