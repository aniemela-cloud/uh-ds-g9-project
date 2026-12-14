import tempfile
import unittest
from pathlib import Path
from unittest.mock import ANY, MagicMock, patch

from modules.hello_logger import HelloLogger
from modules.message import HelloMessage
from modules.router_interface import InterfaceState, NetworkInterface
from modules.router_neighbor import Neighbor


class TestHelloLogger(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.log_file = Path(self.temp_dir.name) / "network.log"
        self.logger = HelloLogger(self.log_file)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_received_hello_records_timestamp_source_and_packet_fields(self):
        message = HelloMessage(
            router_id=2,
            area_id=3,
            network_mask="255.255.255.0",
            hello_interval=10,
            router_priority=5,
            router_dead_interval=40,
            designated_router="192.168.1.1",
            backup_designated_router="192.168.1.3",
            neighbors=[5, 218],
        )

        self.logger.log_received_hello(
            "192.168.1.1",
            65435,
            ("192.168.1.2", 65435),
            message,
        )

        entry = self.log_file.read_text(encoding="utf-8")
        self.assertRegex(entry, r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}")
        self.assertIn(
            "Received Hello on interface 192.168.1.1:65435 "
            "from 192.168.1.2:65435",
            entry,
        )
        self.assertIn("router_id=2", entry)
        self.assertIn("designated_router=192.168.1.1", entry)
        self.assertIn("backup_designated_router=192.168.1.3", entry)
        self.assertIn("neighbors=5,218", entry)

    def test_sent_hello_records_local_and_destination_endpoints(self):
        message = HelloMessage(
            router_id=1,
            area_id=3,
            network_mask="255.255.255.0",
            hello_interval=10,
            router_priority=5,
            router_dead_interval=40,
            neighbors=[5, 218],
        )

        self.logger.log_sent_hello(
            "192.168.1.1",
            65435,
            ("224.0.0.5", 65435),
            message,
        )

        entry = self.log_file.read_text(encoding="utf-8")
        self.assertIn(
            "Sent Hello on interface 192.168.1.1:65435 to 224.0.0.5:65435",
            entry,
        )
        self.assertIn("router_id=1", entry)
        self.assertIn("neighbors=5,218", entry)

    def test_neighbor_creation_and_state_change_are_recorded(self):
        self.logger.log_neighbor_created(
            7, "192.168.1.7", 65435, "192.168.1.2", "INIT"
        )
        self.logger.log_neighbor_status(
            7,
            "192.168.1.7",
            65435,
            "192.168.1.2",
            "INIT",
            "TWO_WAY",
            "received Hello lists this interface as a neighbor",
        )

        entry = self.log_file.read_text(encoding="utf-8")
        self.assertIn(
            "Created neighbor id=192.168.1.2 interface=7 "
            "(192.168.1.7:65435) state=INIT",
            entry,
        )
        self.assertIn(
            "Neighbor id=192.168.1.2 interface=7 "
            "(192.168.1.7:65435) state=INIT->TWO_WAY "
            "reason=received Hello lists this interface as a neighbor",
            entry,
        )

    def test_rejection_failures_neighbor_updates_and_elections_are_recorded(self):
        self.logger.log_ignored_hello(
            7,
            "192.168.1.7",
            65435,
            "192.168.1.2",
            ["hello_interval expected=10 received=5"],
        )
        self.logger.log_send_failure(
            7,
            "192.168.1.7",
            65435,
            ("224.0.0.5", 65435),
            OSError("network unreachable"),
        )
        self.logger.log_receive_failure(
            7,
            "192.168.1.7",
            65435,
            "decode",
            ("192.168.1.2", 65435),
            ValueError("invalid packet"),
        )
        self.logger.log_neighbor_updated(
            7,
            "192.168.1.7",
            65435,
            "192.168.1.2",
            ["priority=1->5"],
        )
        self.logger.log_election_started(7, "192.168.1.7", 65435)
        self.logger.log_election_result(
            7,
            "192.168.1.7",
            65435,
            "192.168.1.7",
            "192.168.1.2",
            "DR",
        )
        self.logger.log_election_failed(
            7,
            "192.168.1.7",
            65435,
            "no eligible routers found",
        )

        entry = self.log_file.read_text(encoding="utf-8")
        self.assertIn("Ignored Hello", entry)
        self.assertIn("hello_interval expected=10 received=5", entry)
        self.assertIn("Failed to send Hello", entry)
        self.assertIn("error=network unreachable", entry)
        self.assertIn("Failed to receive Hello", entry)
        self.assertIn("stage=decode", entry)
        self.assertIn("Updated neighbor id=192.168.1.2", entry)
        self.assertIn("Starting DR/BDR election", entry)
        self.assertIn("Election result", entry)
        self.assertIn("Election failed", entry)

    def test_interface_status_records_role_and_leaders(self):
        self.logger.log_interface_status(
            7,
            "192.168.1.7",
            65435,
            "WAITING",
            "BACKUP",
            "designated-router election",
            "192.168.1.1",
            "192.168.1.2",
        )

        entry = self.log_file.read_text(encoding="utf-8")
        self.assertIn(
            "Interface 7 (192.168.1.7:65435) state=WAITING->BACKUP "
            "reason=designated-router election "
            "designated_router=192.168.1.1 "
            "backup_designated_router=192.168.1.2",
            entry,
        )

    def test_interface_state_change_logs_status(self):
        interface = NetworkInterface(7)
        with patch.object(interface._hello_logger, "log_interface_status") as log_status:
            self.assertTrue(
                interface.set_interface_state(
                    InterfaceState.BACKUP,
                    "test state change",
                )
            )

        log_status.assert_called_once_with(
            7,
            "0.0.0.0",
            None,
            "DOWN",
            "BACKUP",
            "test state change",
            "0.0.0.0",
            "0.0.0.0",
        )

    def test_same_interface_state_does_not_log_status(self):
        interface = NetworkInterface(7)

        with patch.object(interface._hello_logger, "log_interface_status") as log_status:
            self.assertTrue(interface.set_interface_state(InterfaceState.DOWN))

        log_status.assert_not_called()

    def test_invalid_interface_state_does_not_log_status(self):
        interface = NetworkInterface(7)

        with patch.object(interface._hello_logger, "log_interface_status") as log_status:
            self.assertFalse(interface.set_interface_state(-1))

        log_status.assert_not_called()

    def test_send_oserror_is_logged_and_reraised(self):
        interface = NetworkInterface(1)
        interface._networkconnection = MagicMock()
        interface._networkconnection.send_message.side_effect = OSError(
            "network unreachable"
        )

        with patch.object(
            interface._hello_logger, "log_send_failure"
        ) as log_failure:
            with self.assertRaisesRegex(OSError, "network unreachable"):
                interface._send_hello()

        log_failure.assert_called_once_with(
            1,
            interface.get_address(),
            interface.get_port(),
            (interface._destination_ip, interface.get_port()),
            interface._networkconnection.send_message.side_effect,
        )

    def test_receive_oserror_is_logged_and_reraised(self):
        interface = NetworkInterface(1)
        interface._networkconnection = MagicMock()
        interface._networkconnection.check_message.side_effect = OSError(
            "socket unavailable"
        )

        with patch.object(
            interface._hello_logger, "log_receive_failure"
        ) as log_failure:
            with self.assertRaisesRegex(OSError, "socket unavailable"):
                interface._receive_hello()

        log_failure.assert_called_once_with(
            1,
            interface.get_address(),
            interface.get_port(),
            "socket read",
            None,
            interface._networkconnection.check_message.side_effect,
        )

    def test_decode_error_is_logged_and_reraised(self):
        interface = NetworkInterface(1)
        source_address = ("192.168.1.2", 65435)
        interface._networkconnection = MagicMock()
        interface._networkconnection.check_message.return_value = True
        interface._networkconnection.get_message.return_value = (
            b"invalid packet",
            source_address,
        )

        with (
            patch.object(interface._hello_logger, "log_receive_failure") as log_failure,
            patch(
                "modules.router_interface.HelloMessage.from_bytes",
                side_effect=ValueError("invalid packet"),
            ),
        ):
            with self.assertRaisesRegex(ValueError, "invalid packet"):
                interface._receive_hello()

        log_failure.assert_called_once_with(
            1,
            interface.get_address(),
            interface.get_port(),
            "decode",
            source_address,
            ANY,
        )

    def test_interface_poll_oserror_is_logged_and_reraised(self):
        interface = NetworkInterface(1)
        interface._interface_state = InterfaceState.DROTHER
        interface._hello_timer = float("inf")
        interface._networkconnection = MagicMock()
        interface._networkconnection.check_message.side_effect = OSError(
            "poll failed"
        )

        with patch.object(
            interface._hello_logger, "log_receive_failure"
        ) as log_failure:
            with self.assertRaisesRegex(OSError, "poll failed"):
                interface._interface_up()

        log_failure.assert_called_once_with(
            1,
            interface.get_address(),
            interface.get_port(),
            "poll",
            None,
            interface._networkconnection.check_message.side_effect,
        )

    def test_neighbor_data_updates_log_only_changed_values(self):
        interface = NetworkInterface(1)
        neighbor = Neighbor(2)
        neighbor.set_address("192.168.1.2")
        neighbor.set_priority(1)
        interface._neighbors.append(neighbor)
        message = HelloMessage(
            router_id=2,
            area_id=0,
            network_mask="0.0.0.0",
            hello_interval=10,
            router_priority=5,
            router_dead_interval=40,
            designated_router="192.168.1.1",
            backup_designated_router="192.168.1.3",
        )

        with patch.object(
            interface._hello_logger, "log_neighbor_updated"
        ) as log_update:
            interface._handle_neighbor_change(message)

        log_update.assert_called_once_with(
            1,
            interface.get_address(),
            interface.get_port(),
            2,
            [
                "priority=1->5",
                "designated_router=0.0.0.0->192.168.1.1",
                "backup_designated_router=0.0.0.0->192.168.1.3",
            ],
        )

    def test_unchanged_neighbor_data_is_not_logged(self):
        interface = NetworkInterface(1)
        neighbor = Neighbor(2)
        neighbor.set_address("192.168.1.2")
        neighbor.set_priority(5)
        neighbor.set_designated_router("192.168.1.1")
        neighbor.set_backup_router("192.168.1.3")
        interface._neighbors.append(neighbor)
        message = HelloMessage(
            router_id=2,
            area_id=0,
            network_mask="0.0.0.0",
            hello_interval=10,
            router_priority=5,
            router_dead_interval=40,
            designated_router="192.168.1.1",
            backup_designated_router="192.168.1.3",
        )

        with patch.object(
            interface._hello_logger, "log_neighbor_updated"
        ) as log_update:
            interface._handle_neighbor_change(message)

        log_update.assert_not_called()

    def test_election_logs_start_and_result(self):
        interface = NetworkInterface(1)
        interface.set_address("192.0.2.1", "255.255.255.0")
        interface.set_router_priority(1)
        designated = NetworkInterface._ElectionMember(
            2, 8, "192.0.2.2", "192.0.2.2", "0.0.0.0"
        )
        backup = NetworkInterface._ElectionMember(
            3, 5, "192.0.2.3", "0.0.0.0", "192.0.2.3"
        )

        with (
            patch.object(interface, "_elect_designated", return_value=designated),
            patch.object(interface, "_elect_backup", return_value=backup),
            patch.object(interface._hello_logger, "log_election_started") as started,
            patch.object(interface._hello_logger, "log_election_result") as result,
            patch.object(interface._hello_logger, "log_interface_status"),
        ):
            interface._run_election()

        started.assert_called_once_with(
            1,
            "192.0.2.1",
            interface.get_port(),
        )
        result.assert_called_once_with(
            1,
            "192.0.2.1",
            interface.get_port(),
            "192.0.2.2",
            "192.0.2.3",
            "DROTHER",
        )

    def test_failed_election_is_logged_and_error_is_reraised(self):
        interface = NetworkInterface(1)
        with (
            patch.object(interface._hello_logger, "log_election_started") as started,
            patch.object(interface._hello_logger, "log_election_failed") as failed,
        ):
            with self.assertRaisesRegex(Exception, "No eligible routers found"):
                interface._run_election()

        started.assert_called_once_with(
            1,
            interface.get_address(),
            interface.get_port(),
        )
        failed.assert_called_once_with(
            1,
            interface.get_address(),
            interface.get_port(),
            "no eligible routers found",
        )

    def test_receive_hello_logs_decoded_packet_and_network_source(self):
        interface = NetworkInterface(1)
        message = HelloMessage(
            router_id=2,
            area_id=0,
            network_mask="255.255.255.0",
            hello_interval=10,
            router_priority=1,
            router_dead_interval=40,
            router_address="192.168.1.2" # HelloMessage class now holds router
                                         # router_address after interface._receive_hello() call
        )
        source_address = ("192.168.1.2", 65435)
        interface._networkconnection = MagicMock()
        interface._networkconnection.check_message.return_value = True
        interface._networkconnection.get_message.return_value = (
            message.to_bytes(),
            source_address,
        )

        with patch.object(
            interface._hello_logger, "log_received_hello"
        ) as log_hello, patch.object(interface, "receive_event") as receive_event:
            interface._receive_hello()

        log_hello.assert_called_once_with(
            interface.get_address(),
            interface.get_port(),
            source_address,
            message,
        )
        receive_event.assert_called_once_with("HelloReceived", message)

    def test_non_hello_message_is_logged_but_not_dispatched(self):
        interface = NetworkInterface(1)
        message = HelloMessage(
            router_id=2,
            area_id=0,
            network_mask="255.255.255.0",
            hello_interval=10,
            router_priority=1,
            router_dead_interval=40,
            message_type=2,
        )
        packet = b"non-hello packet"
        source_address = ("192.168.1.2", 65435)
        interface._networkconnection = MagicMock()
        interface._networkconnection.check_message.return_value = True
        interface._networkconnection.get_message.return_value = (
            packet,
            source_address,
        )

        with (
            patch(
                "modules.router_interface.HelloMessage.from_bytes",
                return_value=message,
            ),
            patch.object(interface._hello_logger, "log_received_hello") as log_hello,
            patch.object(interface, "receive_event") as receive_event,
        ):
            interface._receive_hello()

        log_hello.assert_called_once_with(
            interface.get_address(),
            interface.get_port(),
            source_address,
            message,
        )
        receive_event.assert_not_called()

    def test_send_hello_logs_packet_after_sending(self):
        interface = NetworkInterface(1)
        interface.set_address("192.168.1.1", "255.255.255.0")
        interface.set_port(65435)
        interface.set_destination_ip("224.0.0.5")
        interface._networkconnection = MagicMock()
        message = HelloMessage.from_interface(interface, interface.id)

        with patch.object(interface._hello_logger, "log_sent_hello") as log_hello:
            interface._send_hello()

        interface._networkconnection.send_message.assert_called_once_with(
            ("224.0.0.5", 65435),
            message.to_bytes(),
        )
        log_hello.assert_called_once_with(
            "192.168.1.1",
            65435,
            ("224.0.0.5", 65435),
            message,
        )

    def test_received_hello_logs_neighbor_creation_and_state_change(self):
        interface = NetworkInterface(1)
        message = HelloMessage(
            router_id=2,
            area_id=0,
            network_mask="0.0.0.0",
            hello_interval=10,
            router_priority=1,
            router_dead_interval=40,
            neighbors=[1],
        )

        with (
            patch.object(interface._hello_logger, "log_neighbor_created") as created,
            patch.object(interface._hello_logger, "log_neighbor_status") as changed,
        ):
            interface._handle_received_message(message)

        created.assert_called_once_with(
            1,
            "0.0.0.0",
            None,
            2,
            "INIT",
        )
        changed.assert_called_once_with(
            1,
            "0.0.0.0",
            None,
            2,
            "INIT",
            "TWO_WAY",
            "received Hello lists this interface as a neighbor",
        )

    def test_mismatched_hello_configuration_is_logged_without_creating_neighbor(self):
        mismatches = (
            ("network_mask", "255.255.255.0", "network_mask", "0.0.0.0"),
            ("hello_interval", 11, "hello_interval", 10),
            ("router_dead_interval", 41, "dead_interval", 40),
        )

        for field, mismatch_value, mismatch_name, expected_value in mismatches:
            with self.subTest(field=field):
                interface = NetworkInterface(1)
                message = HelloMessage(
                    router_id=2,
                    area_id=0,
                    network_mask="0.0.0.0",
                    hello_interval=10,
                    router_priority=1,
                    router_dead_interval=40,
                )
                setattr(message, field, mismatch_value)

                with (
                    patch.object(
                        interface._hello_logger, "log_interface_status"
                    ) as interface_status,
                    patch.object(
                        interface._hello_logger, "log_neighbor_created"
                    ) as neighbor_created,
                    patch.object(
                        interface._hello_logger, "log_neighbor_status"
                    ) as neighbor_status,
                    patch.object(
                        interface._hello_logger, "log_ignored_hello"
                    ) as ignored_hello,
                ):
                    self.assertIsNone(interface._handle_received_message(message))

                self.assertEqual(interface.get_neighbor_ids(), [])
                interface_status.assert_not_called()
                neighbor_created.assert_not_called()
                neighbor_status.assert_not_called()
                ignored_hello.assert_called_once_with(
                    1,
                    "0.0.0.0",
                    None,
                    2,
                    [
                        f"{mismatch_name} expected={expected_value} "
                        f"received={mismatch_value}"
                    ],
                )


if __name__ == "__main__":
    unittest.main()
