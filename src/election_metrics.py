from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime


FIELD = re.compile(r"(?:^| )(\w+)=(\S+)")
ENDPOINT = re.compile(r"\(([^)]+)\)")


@dataclass
class Peer:
    state: str = "UNKNOWN"
    address: str = ""
    last_hello: datetime | None = None
    hello_leaders: tuple[str, str] | None = None
    dead_interval: int = 0
    confirmed_since_change: bool = False


@dataclass
class Interface:
    peers: dict[str, Peer] = field(default_factory=dict)
    leaders: tuple[str, str] | None = None
    membership: datetime | None = None
    election_after_change: bool = False
    takeover: tuple[datetime, str, str] | None = None
    last_timestamp: datetime | None = None


class ElectionMetrics:
    def __init__(self):
        self.interfaces: dict[str, Interface] = {}
        self.samples: dict[str, list[dict]] = {
            "election_convergence": [],
            "failure_detection": [],
            "backup_takeover": [],
        }
        self.unavailable = dict.fromkeys(self.samples, 0)
        self.pending_hello = None

    def add_line(self, line: str) -> None:
        parts = line.rstrip("\r\n").split(" ", 1)
        if len(parts) != 2:
            self._flush_hello()
            return
        try:
            timestamp = datetime.strptime(parts[0], "%Y-%m-%dT%H:%M:%S%z")
        except ValueError:
            self._flush_hello()
            return
        message = parts[1]
        fields = dict(FIELD.findall(message))

        if self.pending_hello:
            _, endpoint, pending_fields, _ = self.pending_hello
            ignored_endpoint = ENDPOINT.search(message)
            ignored = (
                message.startswith("Ignored Hello ")
                and fields.get("router_id") == pending_fields.get("router_id")
                and ignored_endpoint is not None
                and ignored_endpoint.group(1) == endpoint
            )
            if ignored:
                self.pending_hello = None
            else:
                self._flush_hello()

        if message.startswith("Received Hello "):
            match = re.match(r"Received Hello on interface (\S+) from (\S+):\d+ ", message)
            if match and fields.get("router_id"):
                self.pending_hello = (timestamp, match.group(1), fields, match.group(2))
            return

        match = ENDPOINT.search(message)
        if not match:
            return
        endpoint = match.group(1)
        if not message.startswith(("Neighbor ", "Interface ", "Election result ")):
            return
        interface = self.interfaces.setdefault(endpoint, Interface())
        self._check_time(interface, timestamp)

        if message.startswith("Interface ") and fields.get("state") == "DOWN->WAITING":
            self._discard_pending(interface)
            self.interfaces[endpoint] = Interface(last_timestamp=timestamp)
            return

        if message.startswith("Neighbor "):
            router_id = fields.get("id")
            states = fields.get("state", "").split("->")
            if not router_id or len(states) != 2:
                return
            peer = interface.peers.setdefault(router_id, Peer())
            before, after = states
            peer.state = after
            if before != after and (before == "TWO_WAY" or after == "TWO_WAY"):
                self._discard_pending(interface)
                interface.membership = timestamp
                interface.election_after_change = False
                for known_peer in interface.peers.values():
                    known_peer.confirmed_since_change = False

            if after == "DOWN" and "reason=Hello dead interval expired" in message:
                if peer.last_hello is None or peer.last_hello > timestamp:
                    self.unavailable["failure_detection"] += 1
                else:
                    self._add_sample("failure_detection", endpoint, peer.last_hello, timestamp,
                                     router_id=router_id)
                if interface.leaders is None or not peer.address:
                    self.unavailable["backup_takeover"] += 1
                elif interface.leaders[0] == peer.address:
                    backup = interface.leaders[1]
                    if backup == "0.0.0.0" or backup == peer.address:
                        self.unavailable["backup_takeover"] += 1
                    else:
                        interface.takeover = (timestamp, backup, peer.address)
            return

        if message.startswith("Election result "):
            dr = fields.get("designated_router")
            bdr = fields.get("backup_designated_router")
            if not dr or not bdr:
                return
            interface.leaders = (dr, bdr)
            if interface.membership is not None:
                interface.election_after_change = True
            if interface.takeover is not None:
                start, backup, old_dr = interface.takeover
                if dr == backup:
                    self._add_sample("backup_takeover", endpoint, start, timestamp,
                                     backup_router=backup)
                    interface.takeover = None
                elif dr not in (old_dr, "0.0.0.0"):
                    self.unavailable["backup_takeover"] += 1
                    interface.takeover = None
            self._check_agreement(endpoint, interface, timestamp)

    def _check_time(self, interface: Interface, timestamp: datetime) -> None:
        if interface.last_timestamp is not None and timestamp < interface.last_timestamp:
            self._discard_pending(interface)
            interface.peers.clear()
            interface.leaders = None
        interface.last_timestamp = timestamp

    def _flush_hello(self) -> None:
        if not self.pending_hello:
            return
        timestamp, endpoint, fields, address = self.pending_hello
        self.pending_hello = None
        interface = self.interfaces.setdefault(endpoint, Interface())
        self._check_time(interface, timestamp)
        peer = interface.peers.setdefault(fields["router_id"], Peer())
        peer.address = address
        peer.last_hello = timestamp
        dr = fields.get("designated_router")
        bdr = fields.get("backup_designated_router")
        peer.hello_leaders = (dr, bdr) if dr and bdr else None
        interval = fields.get("dead_interval", "")
        peer.dead_interval = int(interval) if interval.isdecimal() else 0
        peer.confirmed_since_change = True
        self._check_agreement(endpoint, interface, timestamp)

    def _check_agreement(self, endpoint: str, interface: Interface, now: datetime) -> None:
        start = interface.membership
        if (start is None or not interface.election_after_change
                or interface.leaders is None or interface.leaders[0] == "0.0.0.0"):
            return
        peers = [peer for peer in interface.peers.values() if peer.state == "TWO_WAY"]
        if not peers:
            return
        if all(
            peer.last_hello is not None
            and peer.confirmed_since_change
            and 0 <= (now - peer.last_hello).total_seconds() <= peer.dead_interval
            and peer.dead_interval > 0
            and peer.hello_leaders == interface.leaders
            for peer in peers
        ):
            self._add_sample("election_convergence", endpoint, start, now,
                             agreeing_peers=len(peers))
            interface.membership = None

    def _discard_pending(self, interface: Interface) -> None:
        if interface.membership is not None:
            self.unavailable["election_convergence"] += 1
        if interface.takeover is not None:
            self.unavailable["backup_takeover"] += 1
        interface.membership = None
        interface.takeover = None
        interface.election_after_change = False

    def _add_sample(self, metric: str, endpoint: str, start: datetime,
                    end: datetime, **details) -> None:
        self.samples[metric].append({
            "interface": endpoint,
            "start": start.isoformat(),
            "end": end.isoformat(),
            "duration_seconds": (end - start).total_seconds(),
            **details,
        })

    def report(self) -> dict:
        self._flush_hello()
        for interface in self.interfaces.values():
            self._discard_pending(interface)
        return {
            name: {
                "sample_count": len(samples),
                "mean_seconds": (
                    sum(sample["duration_seconds"] for sample in samples) / len(samples)
                    if samples else None
                ),
                "unavailable_count": self.unavailable[name],
                "samples": samples,
            }
            for name, samples in self.samples.items()
        }
