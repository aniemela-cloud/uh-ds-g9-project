import unittest
from unittest.mock import patch, MagicMock
from modules.router_interface import NetworkInterface, InterfaceState, InterfaceType
from modules.message import HelloMessage
from modules.router_neighbor import Neighbor, NeighborState

#Notice: Requires configuration test file config/config_test.ini


class TestRouterInterface(unittest.TestCase):
    def setUp(self):
        self.nw_if = NetworkInterface(10)
        self.msg_ok = HelloMessage(
        router_id=9,
        area_id=2,
        network_mask="255.255.255.0",
        hello_interval=2,
        router_priority=2,
        router_dead_interval=4
        )


    def test_invalid_id(self):
        with self.assertRaises(ValueError):
            NetworkInterface("abc")

    def test_valid_new_interface(self):
        """Setting initial values"""
        self.nw_if.new_interface(1,4,"config_test.ini", start_interface=False)
        self.assertEqual(InterfaceType.POINTTOPOINT, self.nw_if.get_interface_type())
        self.assertEqual(InterfaceState.DOWN, self.nw_if.get_interface_state())
        self.assertEqual(4, self.nw_if.get_ip_version())
        self.assertEqual("192.168.1.10", self.nw_if.get_address())
        self.assertEqual("255.255.255.0", self.nw_if.get_mask())
        self.assertEqual(65435, self.nw_if.get_port())
        self.assertEqual("192.168.1.12", self.nw_if.get_destination_ip())
        self.assertEqual(2, self.nw_if.get_hello_interval())
        self.nw_if.set_router_dead_interval("5") #Integer conversion
        self.assertEqual(5, self.nw_if.get_router_dead_interval())
        self.assertEqual(8, self.nw_if.get_router_priority())
        self.assertEqual(2, self.nw_if.get_area_id())

    def test_valid_state(self):
            self.nw_if.set_interface_state(InterfaceState.DR)
            self.assertEqual(InterfaceState.DR, self.nw_if.get_interface_state())

    def test_invalid_state(self):
            self.assertFalse(self.nw_if.set_interface_state(-1))

    def test_valid_set_address(self):
        """Testing IP address change"""
        self.nw_if.set_address("10.0.0.2", "255.0.0.0/20")
        self.assertEqual("10.0.0.2", self.nw_if.get_address())
        self.assertEqual("255.0.0.0/20", self.nw_if.get_mask())

    def test_invalid_set_address(self):
        """Invalid IP address falls back to default values"""
        self.nw_if.set_address("10.0.1", "255.0.0.0/13")
        self.assertEqual("0.0.0.0", self.nw_if.get_address())
        self.assertEqual("0.0.0.0", self.nw_if.get_mask())

    def test_invalid_hello_interval(self):
        self.nw_if.set_hello_interval(200) #Max limit 100
        self.assertEqual(10, self.nw_if.get_hello_interval()) #default 10

    def test_invalid_dead_interval(self):
        self.nw_if.set_router_dead_interval(2000) #Max limit 1000
        self.assertEqual(40, self.nw_if.get_router_dead_interval()) #default 40
        self.nw_if.set_router_dead_interval("a") #Integer conversion
        self.assertEqual(40, self.nw_if.get_router_dead_interval()) #default 40

    def test_invalid_router_priority(self):
        self.nw_if.set_router_priority(-2) #Min limit 1
        self.assertEqual(0, self.nw_if.get_router_priority()) #Default 0

    def test_invalid_area_id(self):
        self.nw_if.set_router_priority("a") #Integer
        self.assertEqual(0, self.nw_if.get_area_id()) #default 0


    def test_valid_designated_router(self):
        self.nw_if.set_designated_router("10.0.0.3")
        self.assertEqual("10.0.0.3", self.nw_if.get_designated_router())

    def test_ivalid_designated_router(self):
        self.assertFalse(self.nw_if.set_designated_router("3"))
        self.assertFalse(self.nw_if.set_designated_router("naapuri"))

    def test_valid_backup_router(self):
        self.nw_if.set_backup_router("10.0.0.4")
        self.assertEqual("10.0.0.4", self.nw_if.get_backup_router())

    def test_ivalid_backup_router(self):
        self.assertFalse(self.nw_if.set_backup_router("4"))
        self.assertFalse(self.nw_if.set_backup_router("vara"))

    def test_match_config_condition(self):
        self.nw_if.new_interface(1,4,"config_test.ini", start_interface=False)

        msg_diff_values = HelloMessage(
        router_id=11,
        area_id=2,
        network_mask="255.255.255.0",
        hello_interval=2,
        router_priority=2,
        router_dead_interval=499
        )
        msg_diff_values.router_address = "192.168.1.12"
        self.assertTrue(self.nw_if._match_config_condition(self.msg_ok))
        self.assertFalse(self.nw_if._match_config_condition(msg_diff_values))


    def test_dr_backup_seen_condition(self):
        msg_dr = HelloMessage(
        router_id=11,
        area_id=2,
        network_mask="255.255.255.0",
        hello_interval=2,
        router_priority=2,
        router_dead_interval=4,
        designated_router= "192.168.1.12",
        backup_designated_router= "0.0.0.0",
        neighbors=[10]
        )
        msg_dr.router_address = msg_dr.designated_router
        nb = Neighbor(msg_dr.router_id)
        self.nw_if._neighbors.append(nb)
        self.nw_if.set_interface_state(InterfaceState.WAITING)
        self.assertTrue(self.nw_if._backup_seen_condition(msg_dr))

    def test_bdr_backup_seen_condition(self):
        msg_bdr = HelloMessage(
        router_id=11,
        area_id=2,
        network_mask="255.255.255.0",
        hello_interval=2,
        router_priority=2,
        router_dead_interval=4,
        designated_router= "0.0.0.0",
        backup_designated_router= "192.168.1.12",
        neighbors=[10]
        )
        msg_bdr.router_address = "192.168.1.12"
        self.nw_if.set_interface_state(InterfaceState.WAITING)
        nb = Neighbor(msg_bdr.router_id)
        self.nw_if._neighbors.append(nb)
        self.assertTrue(self.nw_if._backup_seen_condition(msg_bdr))

    def test_bdr_backup_seen_not_waiting_condition(self):
        msg_bdr = HelloMessage(
        router_id=11,
        area_id=2,
        network_mask="255.255.255.0",
        hello_interval=2,
        router_priority=2,
        router_dead_interval=4,
        designated_router= "0.0.0.0",
        backup_designated_router= "192.168.1.12"
        )
        msg_bdr.router_address = "192.168.1.12"
        self.nw_if.set_interface_state(InterfaceState.LOOPBACK)
        self.assertFalse(self.nw_if._backup_seen_condition(msg_bdr))

    def test_new_neighbor_condition(self):
        self.assertTrue(self.nw_if._new_neighbor_condition(self.msg_ok))

    def test_not_new_neighbor_condition(self):
        """Old known neighbor"""
        nb = Neighbor(9)
        self.nw_if._neighbors.append(nb)
        self.assertFalse(self.nw_if._new_neighbor_condition(self.msg_ok))

    def test_empty_new_neighbor_condition(self):
        """Interface has no neighbors yet"""
        self.assertTrue(self.nw_if._new_neighbor_condition(self.msg_ok))


    def test_ok_twoway_condition(self):
        msg_nb = HelloMessage(
        router_id="192.168.1.12",
        area_id=2,
        network_mask="255.255.255.0",
        hello_interval=2,
        router_priority=2,
        router_dead_interval=4,
        neighbors= [10, 9]
        )
        nb = Neighbor(msg_nb.router_id)
        nb.set_neighbor_state(NeighborState.INIT)
        self.nw_if.set_interface_state(InterfaceState.WAITING)
        self.nw_if._neighbors.append(nb)
        self.assertTrue(self.nw_if._twoway_condition(msg_nb))

    def test_nok_twoway_condition(self):
        msg_nb = HelloMessage(
        router_id=11,
        area_id=2,
        network_mask="255.255.255.0",
        hello_interval=2,
        router_priority=2,
        router_dead_interval=4,
        neighbors= []
        )
        msg_nb.router_address = "192.168.1.12"
        self.nw_if.set_address("192.168.1.1", "255.255.255.0")
        self.assertFalse(self.nw_if._twoway_condition(msg_nb))

    def test_priority_same_condition(self):
        nb = Neighbor(9)
        self.nw_if._neighbors.append(nb)
        nb.set_priority(2)
        self.assertTrue(self.nw_if._priority_same_condition(self.msg_ok))

    def test_leaders_same_condition(self):
        msg_dr = HelloMessage(
        router_id="0.0.0.3",
        area_id=2,
        network_mask="255.255.255.0",
        hello_interval=2,
        router_priority=2,
        router_dead_interval=4,
        designated_router= "192.168.1.11",
        backup_designated_router= "192.168.1.22"
        )
        nb = Neighbor(msg_dr.router_id)
        nb.set_designated_router(msg_dr.designated_router)
        nb.set_backup_router(msg_dr.backup_designated_router)
        self.nw_if._neighbors.append(nb)
        self.nw_if.set_designated_router(msg_dr.designated_router)
        self.nw_if.set_backup_router(msg_dr.backup_designated_router)
        self.assertTrue(self.nw_if._leaders_same_condition(msg_dr))

    def test_not_conflict_condition(self):
        msg_dr = HelloMessage(
        router_id=10,
        area_id=2,
        network_mask="255.255.255.0",
        hello_interval=2,
        router_priority=2,
        router_dead_interval=4,
        designated_router= "192.168.1.33",
        backup_designated_router= "192.168.1.11"
        )
        msg_dr.router_address = "192.168.1.1"
        self.nw_if.set_designated_router("192.168.1.33")
        self.nw_if.set_backup_router("192.168.1.11")
        self.assertFalse(self.nw_if._conflict_condition(msg_dr))

    def test_is_conflict_condition(self):
        msg_dr = HelloMessage(
        router_id=10,
        area_id=2,
        network_mask="255.255.255.0",
        hello_interval=2,
        router_priority=2,
        router_dead_interval=4,
        designated_router= "192.168.1.11",
        backup_designated_router= "192.168.1.33"
        )
        msg_dr.router_address = "192.168.1.1"
        self.nw_if.set_designated_router("192.168.1.33")
        self.nw_if.set_backup_router("192.168.1.11")
        self.assertTrue(self.nw_if._conflict_condition(msg_dr))


    def test_handle_received_message(self):
        #Conditions and events are mainly tested elsewhere

        #New neighbor noticed and created
        self.nw_if.set_address("192.168.0.1", "255.255.255.0")
        self.nw_if.set_hello_interval(2)
        self.nw_if.set_router_priority(2)
        self.nw_if.set_router_dead_interval(4)
        self.nw_if._handle_received_message(self.msg_ok)
        self.assertIn(9, self.nw_if.get_neighbor_ids())

    def test_handle_backup_seen(self):
        msg_dr = HelloMessage(
        router_id=3,
        area_id=2,
        network_mask="255.255.255.0",
        hello_interval=2,
        router_priority=2,
        router_dead_interval=4,
        designated_router= "192.168.1.55",
        backup_designated_router= "10.10.10.10",
        neighbors= [10,2,44]
        )
        msg_dr.router_address = msg_dr.backup_designated_router
        self.nw_if._handle_backup_seen(msg_dr)
        self.assertEqual(self.nw_if._interface_state, InterfaceState.DROTHER)
        self.assertIn(3, self.nw_if.get_neighbor_ids())

    def test_handle_twoway(self):
        nb = Neighbor(self.msg_ok.router_id)
        self.nw_if._neighbors.append(nb)
        self.nw_if._handle_twoway(self.msg_ok)
        self.assertEqual(nb.get_neighbor_state(), NeighborState.TWO_WAY)

    def test_handle_neighbor_change(self):
        nb = Neighbor(self.msg_ok.router_id)
        self.nw_if._neighbors.append(nb)
        self.assertEqual(nb.get_neighbor_id(),self.msg_ok.router_id)
        self.nw_if._handle_neighbor_change(self.msg_ok)
        nb = self.nw_if.get_neighbor(self.msg_ok.router_id)
        self.assertEqual(nb.get_priority(),self.msg_ok.router_priority)

    def test_handle_neighbor_dead(self):
        self.nw_if.set_router_dead_interval(4)
        neighbors = []
        for neighbor_id, address in (
            (2, "192.168.1.2"),
            (3, "192.168.1.3"),
            (4, "192.168.1.4"),
        ):
            neighbor = Neighbor(neighbor_id)
            neighbor.set_address(address)
            neighbor.set_neighbor_state(NeighborState.TWO_WAY)
            neighbors.append(neighbor)
        self.nw_if._neighbors = neighbors

        with patch(
            "modules.router_neighbor.time.monotonic",
            side_effect=[0, 0, 3],
        ):
            for neighbor in neighbors:
                neighbor.set_timer()

        with patch(
            "modules.router_interface.time.monotonic",
            return_value=5,
        ), patch.object(
            self.nw_if._hello_logger,
            "log_neighbor_status",
        ) as log_neighbor_status:
            self.nw_if._handle_neighbor_dead()

            self.assertEqual(
                [neighbor.get_neighbor_state() for neighbor in neighbors],
                [
                    NeighborState.DOWN,
                    NeighborState.DOWN,
                    NeighborState.TWO_WAY,
                ],
            )
            self.assertTrue(self.nw_if._electionflag)
            self.assertEqual(log_neighbor_status.call_count, 2)
            self.assertCountEqual(
                [call.args[3] for call in log_neighbor_status.call_args_list],
                [2, 3],
            )
            for call in log_neighbor_status.call_args_list:
                self.assertEqual(call.args[4:6], ("TWO_WAY", "DOWN"))
                self.assertEqual(call.args[6], "Hello dead interval expired")

            self.nw_if._handle_neighbor_dead()
            self.assertEqual(log_neighbor_status.call_count, 2)

