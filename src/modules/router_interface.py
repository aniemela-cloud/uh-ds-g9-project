from enum import Enum
from pathlib import Path
import configparser
import time
from modules.message import HelloMessage
from modules.hello_logger import HelloLogger
import ipaddress
from modules.router_neighbor import Neighbor, NeighborState
from modules.router_connection import SocketConnection

debug = 0 #Set to 1 for debugging prints
debug_less = 1
WAIT = 0.1 #Sleep time

class InterfaceType(Enum):
    POINTTOPOINT = 1
    BROADCAST = 2 #default
    NBMA = 3
    POINTTOMULTIPOINT = 4
    VIRTUAL = 5

class InterfaceState(Enum):
    DOWN = 0 #default
    LOOPBACK = 1
    POINTTOPOINT = 2
    WAITING = 3
    DROTHER = 4
    BACKUP = 5
    DR = 6

def is_valid_ip(ip):
    """Validates that IPv4 or IPv6 address is right format"""
    try:
        ipaddress.ip_address(ip)
        return True
    except ValueError:
        return False

def is_valid_network(network):
    """Validates that IPv4 or IPv6 network mask address is right format"""
    try:
        ipaddress.ip_network(network)
        return True
    except ValueError:
        return False

class NetworkInterface:
    class _ElectionMember():
        """ A simple data class for the (backup) designated router election.
        """
        def __init__(self, router_id: int, priority: int, ip_address: str, 
                     designated_router: str, backup_router: str):
            self.router_id = router_id
            self.priority = priority
            self.ip_address = ip_address
            self.designated_router = designated_router
            self.backup_router = backup_router
        
        def __str__(self):
            return (
                "_ElectionMember:"
                f"Router priority: {self.priority}\n"
                f"IP address {self.ip_address}\n"
                f"Reported designated router {self.designated_router}\n"
                f"Reported backup router {self.backup_router}\n"
            )

    def __init__(self, given_id:int):
        try:
            self.id = int(given_id)
        except ValueError:
            raise ValueError("ID must be an integer")
        self._interface_type = InterfaceType.BROADCAST
        self._interface_state = InterfaceState.DOWN
        self._config_file = None
        self._ip_version = 4
        self._ip_address = "0.0.0.0"
        self._ip_mask = "0.0.0.0"
        self._port = None
        self._destination_ip = "0.0.0.0"
        self._area_id = 0 #Documentation says 32bit 0.0.0.0?
        self._router_priority = 0
        self._networkconnection = None

        #Timers
        self._hello_interval = 10
        self._router_dead_interval = 40
        self._hello_timer = None
        self._wait_timer = None
        self._receive_hello_timer = None

        self._designated_router = "0.0.0.0"
        self._backup_designated_router = "0.0.0.0"

        self._neighbors = []
        self._counter = 0
        self._hello_logger = HelloLogger()
        self._electionflag = False


    def new_interface(self, interface_type:int, ip_version:int, config_file:str, start_interface=False):
        """Method reads configuration data from given file and 
        checks all data is found before updating values. 
        If data is incorrect falls back to default values.
        Start_interface parameter defines if interface is turned up or not in the end."""

        #Setting type and IP version
        try:
            self._interface_type = InterfaceType(interface_type)
        except ValueError:
            raise ValueError(f"Invalid interface type [{interface_type}]")
        if ip_version not in (4, 6):
            raise ValueError(f"Invalid IP version [{ip_version}]")
        self._ip_version = ip_version

        #Reading values from config file
        config = configparser.ConfigParser()
        self._config_file = config_file
        config_path = Path(__file__).parent.parent / "config" / config_file
        if not config.read(config_path):
            raise FileNotFoundError(f"Config file not found: {config_path}")

        required = [("network", "ip_address"), ("network", "ip_mask"), ("network", "area_id"), 
                    ("network", "port"), ("network", "destination"),
        ("interval", "hello"), ("interval", "dead"), ("router", "priority")]

        for section, key in required:
            if section not in config:
                raise ValueError(f"Missing section [{section}]")
            if key not in config[section]:
                raise ValueError(f"Missing key '{key}' in section [{section}]")

        #Setting values from config file
        try:
            self.set_address(config.get("network", "ip_address", fallback="0.0.0.0"),
                                config.get("network", "ip_mask", fallback="0.0.0.0"))
        except ValueError:
            self.set_address("0.0.0.0", "0.0.0.0")
        try:
            self.set_port(config.getint("network", "port", fallback=None))
        except ValueError:
            self.set_port(None)
        try:
            self.set_destination_ip(config.get("network", "destination", fallback="0.0.0.0"))
        except ValueError:
            self.set_destination_ip("0.0.0.0")

        try:
            self.set_area_id(config.getint("network", "area_id", fallback="0"))
        except ValueError:
            self.set_area_id("0")
        try:
            self.set_hello_interval(config.getint("interval", "hello", fallback="10"))
        except ValueError:
            self.set_hello_interval("10")
        try:
            self.set_router_dead_interval(config.getint("interval", "dead", fallback="40"))
        except ValueError:
            self.set_router_dead_interval("40")
        try:
            self.set_router_priority(config.getint("router", "priority", fallback="0"))
        except ValueError:
            self.set_router_priority("0")

        #Create Socket
        self._networkconnection = SocketConnection()

        #Starting the interface
        if start_interface:
            self._interface_up()


    #Methods for get and set init values

    def get_id(self) -> int:
        return self.id

    def get_interface_type(self) -> InterfaceType:
        return self._interface_type

    def set_interface_state(
        self,
        state: InterfaceState,
        reason: str = "unspecified",
    ) -> bool:
        """Switches state"""
        if not isinstance(state, InterfaceState):
            return False
        previous_state = self._interface_state
        if debug: print(f"Updating state: previous={previous_state.name} new={state.name}")
        if previous_state == InterfaceState.WAITING\
            and state.value > InterfaceState.WAITING.value\
            and self._hello_timer is None:
                self._hello_timer = time.monotonic() + self.get_hello_interval()
        self._interface_state = state
        if previous_state != state:
            self._hello_logger.log_interface_status(
                self.id,
                self._ip_address,
                self._port,
                previous_state.name,
                state.name,
                reason,
                self._designated_router,
                self._backup_designated_router,
            )
        return True

    def get_interface_state(self) -> InterfaceState:
        return self._interface_state

    def set_address(self, ip_address:str, ip_mask:str):
        """Set IP address and mask, validate given values"""
        if( (is_valid_ip(ip_address)) & (is_valid_network(ip_mask)) ):
            self._ip_address = ip_address
            self._ip_mask = ip_mask
        return False

    def get_ip_version(self) -> int:
        return self._ip_version

    def get_address(self) -> str:
        return self._ip_address

    def set_port(self, port:int) -> bool:
        try:
            self._port = int(port)
            return True
        except ValueError:
            return False

    def get_port(self) -> int:
        return self._port

    def set_destination_ip(self, destination:str) -> bool:
        if is_valid_ip(destination):
            self._destination_ip = destination
            return True
        return False

    def get_destination_ip(self) -> int:
        return self._destination_ip

    def get_mask(self) -> str:
        return self._ip_mask

    def set_area_id(self, area_id:int):
        try:
            self._area_id = int(area_id)
            return True
        except ValueError:
            return False

    def get_area_id(self) -> int:
        return self._area_id

    def set_hello_interval(self, hello_interval:int)->bool:
        try:
            value = int(hello_interval)
            if not 1 <= value <= 100: # Min and Max
                return False
            self._hello_interval = value
            return True
        except ValueError:
            return False

    def get_hello_interval(self)->int:
        return self._hello_interval

    def set_router_dead_interval(self, router_dead_interval:int) ->bool:
        try:
            value = int(router_dead_interval)
            if not 1 <= value <= 1000: # Min and Max
                return False
            self._router_dead_interval = value
            return True
        except ValueError:
            return False

    def get_router_dead_interval(self)->int:
        return self._router_dead_interval

    def set_router_priority(self, router_priority:int)->bool:
        try:
            value = int(router_priority)
            if not 0 <= value <= 17000: # Min and Max
                return False
            self._router_priority = value
            return True
        except ValueError:
            return False

    def get_router_priority(self)->int:
        return self._router_priority

    def set_designated_router(self, designated_router:str)->bool:
        """Seting Designated router IP address and its validation"""
        if(is_valid_ip(designated_router)):
            self._designated_router = designated_router
            return True
        return False

    def get_designated_router(self)->str:
        return self._designated_router

    def set_backup_router(self, backup_router:str)->bool:
        """Setting Designated backup router IP address and its validation"""
        if(is_valid_ip(backup_router)):
            self._backup_designated_router = backup_router
            return True
        return False

    def get_backup_router(self)->str:
        return self._backup_designated_router


    #Methods for running and timers

    def stop_wait_timer(self)->bool:
        """Stops router dead interval timer before it expires"""
        self._wait_timer = None
        return True

    def _interface_up(self):
        """Looping Interface based on its status.
        Each status case calls methods it should be running.
        """
        print("Interface is getting up")
        if debug: state_log = self._interface_state

        while True:
            if debug:
                #Print the state changes
                if state_log!=self._interface_state: 
                    print("InterfaceStatus: ", self._interface_state.name)
                    state_log = self._interface_state

            match self._interface_state:
                case InterfaceState.DOWN:

                    #Connect Networkconnection thingy
                    if debug: print("Attempting connect_network on ",(self.get_address(),self._port))
                    if not self._networkconnection.connect_network((self.get_address(),self._port)):
                        ### Something went badly wrong
                        raise Exception("oh no the network did not connect")

                    #Join the multicast!
                    self._networkconnection.join_multicast((self._destination_ip, self._port))

                    self.set_interface_state(
                        InterfaceState.WAITING,
                        "network connection established",
                    )

                    #Initialize waiting timer
                    self._wait_timer = time.monotonic() + self._router_dead_interval

                    #initialize Hello timer
                    self._hello_timer = time.monotonic() + self._hello_interval

                case InterfaceState.LOOPBACK:
                    pass

                case InterfaceState.POINTTOPOINT:
                    pass

                case InterfaceState.WAITING:
                    
                    # First, we send out hello
                    if time.monotonic() >= self._hello_timer:
                        if debug: print("Time to send a hello...")
                        self._send_hello()
                        # Reset timer
                        self._hello_timer = time.monotonic() + self._hello_interval

                    # Second, get messages
                    self._poll_hello()
                    # Received message changes status or it runs election

                    # Check if waiting timer has expired
                    if time.monotonic() >= self._wait_timer:
                        # the run_election_stuff will assign us a state
                        self._electionflag = True
                        self.stop_wait_timer()
                        if debug: print("Waiting is over.")


                case InterfaceState.DROTHER | InterfaceState.BACKUP | InterfaceState.DR:
                    if debug: print("\nLooping normal operation as DR/BDR/DROTHER")
                    # First, we send out hello if the interval has expired
                    if time.monotonic() >= self._hello_timer:
                        if debug: print("Time to send a hello...")
                        self._send_hello()
                        # Reset timer
                        self._hello_timer = time.monotonic() + self._hello_interval

                    # Second, we take in one message if there are any
                    self._poll_hello()
#                    if debug: time.sleep(WAIT) #slow down while debuging

                    # Third, check whether any neighbor has died.
                    if debug: print("Check dead neighbors")
                    for nb in self._neighbors:
                        if ((nb.get_timer()+self.get_router_dead_interval())< time.monotonic()
                            and nb.get_neighbor_state() != NeighborState.DOWN):
                            if debug_less: print(f"\t This one has died: {nb.get_address()}")
                            self.receive_event("KillNbr")
                            if debug_less: print(f"\t It is now down.")

                    #if no messages, sleep for a second
                    else:
                        if self._networkconnection is not None \
                            and not self._networkconnection.check_message():
                            if debug: print("Sleeping")
                            time.sleep(WAIT)

                case _:
                    raise Exception("Interface is stateless")
            if self._electionflag:
                self._electionflag = False
                self._run_election()


    def _interface_down(self):
        """Set values to default. Stop timers. Remove adjacensies."""
        self._wait_timer = None
        self._hello_timer = None
        self.new_interface(2, 4, self._config_file, False)


# Methods for EVENT HANDLING, triggered from received message

    def receive_event(self, interface_event, message=None):
        """Actions based on events"""
        if debug: print("\nEvent starts", interface_event)
        if interface_event=="HelloReceived":
            self._handle_received_message(message)
        elif interface_event=="BackUpSeen":
            self._handle_backup_seen(message)
        elif interface_event=="2-WayReceived":
            self._handle_twoway(message)
        elif interface_event=="1-WayReceived":
            self._handle_oneway(message)
            if debug: print("1way over")
        elif interface_event=="NeighborChange":
            self._handle_neighbor_change(message)
        elif interface_event=="KillNbr":
            self._handle_neighbor_dead()
        else:
            raise Exception("Unknown Interface Event")
        if debug: print("End of event:", interface_event)

# Conditions for MESSAGE processing

    def _hello_config_mismatches(self, message: HelloMessage) -> list[str]:
        """Return the configured Hello fields that do not match a packet."""
        mismatches = []
        if message.router_id == self.get_id():
            mismatches.append(
                f"router_id expected not {self.id} "
                f"received={message.router_id}"
            )
        if message.network_mask != self._ip_mask:
            mismatches.append(
                f"network_mask expected={self._ip_mask} "
                f"received={message.network_mask}"
            )
        if message.hello_interval != self._hello_interval:
            mismatches.append(
                f"hello_interval expected={self._hello_interval} "
                f"received={message.hello_interval}"
            )
        if message.router_dead_interval != self._router_dead_interval:
            mismatches.append(
                f"dead_interval expected={self._router_dead_interval} "
                f"received={message.router_dead_interval}"
            )
        return mismatches


    def _match_config_condition(self, message:HelloMessage) -> bool:
        """Validates if Hello message has same parameters as this interface"""
        #if debug: print("Conditions, mask:", message.network_mask , self._ip_mask,"Hellointerval:", message.hello_interval , self._hello_interval, "Deadinterval:", message.router_dead_interval , self._router_dead_interval)
        return not self._hello_config_mismatches(message)

    def _backup_seen_condition(self, message:HelloMessage) -> bool:
        """Validates if after bootup received Hello has DR or BDR"""
        if self._twoway_condition(message):
            return (self._interface_state == InterfaceState.WAITING and 
                ((message.router_address == message.designated_router and 
                message.backup_designated_router == "0.0.0.0") or 
                (message.router_address == message.backup_designated_router)))
        else:
            return False

    def _new_neighbor_condition(self, message:HelloMessage) -> bool:
        """Validates if Hello message has a new (unknown) neighbor ID"""
        return message.router_id not in self.get_neighbor_ids()

    def _twoway_condition(self, message:HelloMessage) -> bool:
        """Validates if this interface is included on neighbors list
        and it is not in down state"""
        nb = self.get_neighbor(message.router_id)
        if nb:
            return (nb.get_neighbor_state().value>NeighborState.DOWN.value) and (self.get_id() in message.neighbors)
        return False

    def _priority_same_condition(self, message):
        """Validates if priority has changed"""
        nb = self.get_neighbor(message.router_id)
        return (message.router_priority == nb.get_priority())

    def _leaders_same_condition(self, message):
        """Validates if neighbors DR/BDR have changed"""
        nb = self.get_neighbor(message.router_id)
        return (message.designated_router==nb.get_designated_router() and
                message.backup_designated_router==nb.get_backup_router())

    def _conflict_condition(self, message):
        """Does it have other DR/BDR than in this interface"""
        return not (message.designated_router == self.get_designated_router() and
                 message.backup_designated_router == self.get_backup_router())


# Methods for MESSAGE HANDLING

    def _handle_received_message(self, message:HelloMessage):
        if debug_less: print("Handling received message, from", message.router_id, message.router_address)
        #Init sender neighbor
        nb = None

        # Check hello has same network and timer parameters
        mismatches = self._hello_config_mismatches(message)
        if mismatches:
            #Parameters do not match so message is not processed
            if debug: print("\tDid not match conditions")
            self._hello_logger.log_ignored_hello(
                self.id,
                self._ip_address,
                self._port,
                message.router_id,
                mismatches,
            )
            return

        # After bootup waiting if network has already selected leaders
        if self._backup_seen_condition(message):
            self.receive_event("BackUpSeen", message)
            return

        # Is the neighbor ID from new previously unknown router
        if self._new_neighbor_condition(message):
            if debug: print("New neighbor detected", message.router_id, message.router_address, "My ID", self.id)
            nb = self.create_neighbor(message)
            if not nb:
                raise("Could not create a new neighbor")
            nb.set_timer()
            if debug: print("\tNeighbor created: ", message.router_id, message.router_address, "\n\tDR/BDR:", message.designated_router, message.backup_designated_router)

            # Does it know this inteface or not
            if self._twoway_condition(message):
                if debug: print("Trigger 2-WAY event")
                self.receive_event("2-WayReceived", message)
                # NeighborChange
            else:
                if debug: print("Trigger 1-WAY event")
                self.receive_event("1-WayReceived", message)
                #TODO goes where
            if debug: print("End of trigger")

        else:
            if debug: print("OLD neighbor detected, id:", message.router_id, "neighbors:", self.get_neighbor_ids())

            #This is a known neighbor
            nb = self.get_neighbor(message.router_id)

            # Does it know this inteface or not
            #TODO this repeats bc has to be done before other updates
            if self._twoway_condition(message):
                if debug: print("TRIGGER 2-WAY event (old nb)")
                self.receive_event("2-WayReceived", message)
            else:
                if debug: print("TRIGGER 1-WAY event (old nb)")
                self.receive_event("1-WayReceived", message)

            #Has its priority changed
            if not self._priority_same_condition(message):
                if debug: print("TRIGGER NeigborChange (old nb), priority")
                self.receive_event("NeighborChange", message)

            #Has it been DR/BDR and is not anymore, or is now declaring to be
            elif not self._leaders_same_condition(message):
                if debug: print("TRIGGER NeigborChange (old nb), leader change")
                self.receive_event("NeighborChange", message)

            #Does it have other DR/BDR than in this interface
            elif self._conflict_condition(message):
                #Only for debuging bc 2-WAY condition should take care of this, change is disabled
                #self.receive_event("NeighborChange", message)
                if debug_less: 
                    print("Conflict: neighbor has other DR/BR")
                    print("\tMy DR,BDR:", self.get_designated_router(), self.get_backup_router())
                    print("\tIts DR,BDR:", message.designated_router, message.backup_designated_router)
            if debug_less:
                if not self._conflict_condition(message):
                    if debug_less: print("\tNeighbor has same DR/BDR")
            #Nothing has changed, just update timer
            nb.set_timer()
        if debug: print("End of handling received message from", message.router_address)


    def _handle_backup_seen(self, message:HelloMessage):
        """While waiting message with leader info is received"""
        if debug: print("\tHandling BackUpSeen starts")
        self.set_interface_state(
            InterfaceState.DROTHER,
            "received Hello announcing an existing DR or BDR",
        )
        #Create new neighbor
        # Is the neighbor ID from new previously unknown router
        nb = self.create_neighbor(message)
        if not nb:
            #It was an old neighbor
            nb = self.get_neighbor(message.router_id)
        nb.set_timer()

        #Set 2-way if exists
        if self.get_id() in message.neighbors:
            nb.set_neighbor_state(NeighborState.TWO_WAY)
        nb.set_neighbor_state(NeighborState.INIT)


        self._hello_logger.log_neighbor_created(
            self.id,
            self._ip_address,
            self._port,
            nb.get_neighbor_id(),
            nb.get_neighbor_state().name,
        )
        #then go towards election
        self._handle_neighbor_change(message)

    def _handle_neighbor_change(self, message: HelloMessage)->bool:
        """Updating changed neighbor data and triggering election"""

        if debug: print("Neighbor change starts")
        nb = self.get_neighbor(message.router_id)
#        if debug: print("Neighbor instance found? ", nb.get_neighbor_id())
        if not isinstance(nb, Neighbor):
            raise Exception("Non-existing neighbor.")
        previous_address = nb.get_address()
        previous_priority = nb.get_priority()
        previous_designated_router = nb.get_designated_router()
        previous_backup_designated_router = nb.get_backup_router()
        #Update data
        nb.set_address(message.router_address)
        nb.set_priority(message.router_priority)
        nb.set_designated_router(message.designated_router)
        nb.set_backup_router(message.backup_designated_router)
        changes = []
        if previous_priority != nb.get_priority():
            changes.append(f"priority={previous_priority}->{nb.get_priority()}")
        if previous_designated_router != nb.get_designated_router():
            changes.append(
                "designated_router="
                f"{previous_designated_router}->{nb.get_designated_router()}"
            )
        if previous_backup_designated_router != nb.get_backup_router():
            changes.append(
                "backup_designated_router="
                f"{previous_backup_designated_router}->{nb.get_backup_router()}"
            )
        if changes:
            self._hello_logger.log_neighbor_updated(
                self.id,
                self._ip_address,
                self._port,
                nb.get_neighbor_id(),
                changes,
            )
        #Update TTL
        nb.set_timer()
        #Run election with updated data
        self._electionflag = True
        return

    def _handle_twoway(self, message):
        nb = self.get_neighbor(message.router_id)
        previous_state = nb.get_neighbor_state()
        if nb.set_neighbor_state(NeighborState.TWO_WAY):
            if previous_state != NeighborState.TWO_WAY:
                self._hello_logger.log_neighbor_status(
                    self.id,
                    self._ip_address,
                    self._port,
                    nb.get_neighbor_id(),
                    previous_state.name,
                    NeighborState.TWO_WAY.name,
                    "received Hello lists this interface as a neighbor",
                )
            #TODO does need to trigger neighbor change?
            if debug: print("Trigger NeighborChange from 2-WAY")
            self.receive_event("NeighborChange", message)
            return True
        return False

    def _handle_oneway(self, message):
        if debug: print("Handling 1-way")
        nb = self.get_neighbor(message.router_id)
        previous_state = nb.get_neighbor_state()
        if nb.set_neighbor_state(NeighborState.INIT):
            if previous_state != NeighborState.INIT:
                self._hello_logger.log_neighbor_status(
                    self.id,
                    self._ip_address,
                    self._port,
                    nb.get_neighbor_id(),
                    previous_state.name,
                    NeighborState.INIT.name,
                    "received Hello does not list this interface as a neighbor",
                )
            if debug: print("State set to INIT")
            return True
        return False

    def _handle_neighbor_dead(self):
        """KillNbr set neighbor status to down"""
        if debug: print("Killing a neighbor..")
        now = time.monotonic()
        for nb in self._neighbors:
            timer = nb.get_timer()
            if (
                nb.get_neighbor_state() != NeighborState.DOWN
                and timer is not None
                and timer + self.get_router_dead_interval() < now
            ):
                previous_state = nb.get_neighbor_state()
                nb.set_neighbor_state(NeighborState.DOWN)
                self._hello_logger.log_neighbor_status(
                    self.id,
                    self._ip_address,
                    self._port,
                    nb.get_neighbor_id(),
                    previous_state.name,
                    NeighborState.DOWN.name,
                    "Hello dead interval expired",
                )
                self._electionflag = True

    #Methods for Hello messages

    def _send_hello(self):
        """Triggers Message class to send a Hello message"""
        if debug: print("Sending hello from ", self._ip_address, ":", self._port, "to", self._destination_ip)
        message = HelloMessage.from_interface(self, self.id)
        message_bytes = message.to_bytes()
        destination_address = (self._destination_ip, self._port)
        try:
            self._networkconnection.send_message(destination_address, message_bytes)
        except OSError as error:
            self._hello_logger.log_send_failure(
                self.id,
                self._ip_address,
                self._port,
                destination_address,
                error,
            )
            raise
        self._hello_logger.log_sent_hello(
            self._ip_address,
            self._port,
            destination_address,
            message,
        )

    def _log_receive_failure(self, stage: str, sender_address, error: Exception):
        self._hello_logger.log_receive_failure(
            self.id,
            self._ip_address,
            self._port,
            stage,
            sender_address,
            error,
        )


    def _poll_hello(self)-> bool:
        try:
            message_available = self._networkconnection.check_message()
        except OSError as error:
            self._log_receive_failure("poll", None, error)
            raise
        if message_available:
            if debug: print("Receiving hellos")
            self._receive_hello()
            return True
        #if debug: print("No hello messages in socket")
        return False

    def _receive_hello(self):
        """Based on received message
        creates a neighbor or updates an old"""
        try:
            if not self._networkconnection.check_message():
                return
            message_bytes, sender_address  = self._networkconnection.get_message()
            sender_ip, sender_port = sender_address
        except OSError as error:
            self._log_receive_failure("socket read", None, error)
            raise
        try:
            message = HelloMessage.from_bytes(message_bytes)
        except ValueError as error:
            self._log_receive_failure("decode", sender_address, error)
            raise
        message.router_address = sender_ip
        self._hello_logger.log_received_hello(
            self._ip_address,
            self._port,
            sender_address,
            message,
        )
        if (message.message_type == 1):
            self.receive_event("HelloReceived", message)
        return

    def sayhello(self):
        """Method for testing this class"""
        print(f"Hello! I am an interface instance id: {self.id} Hello interval {self._hello_interval}")

    def sayhello2(self):
        """Method for testing this class"""
        print(f"Hello from thread 2!")

#Methods for Neighboring

    def get_neighbor_ids(self)->list:
        """Returns a list of neighbor IDs"""
        #TODO Improve eg. add validation that appends only active neighbors based on NeighborState
        neighbor_ids = []
        for member in self._neighbors:
             neighbor_ids.append(member.get_neighbor_id())
        return neighbor_ids

    def get_neighbors(self)->list:
        """Returns a list of neighbor IPs"""
        neighbor_ips = []
        for member in self._neighbors:
        #TODO add validation that appends only active neighbors based on NeighborState
             neighbor_ips.append(member.get_address())
        return neighbor_ips

    def get_neighbor(self, router_id)->Neighbor:
        """Returns a neighbor instance based on its id"""
        for nb in self._neighbors:
            if nb.get_neighbor_id() == router_id:
                return nb
        return None

    def create_neighbor(self, message:HelloMessage)->Neighbor:
        """Creates a new neighbor or returns false for duplicate"""
        nb = None
        if self._new_neighbor_condition(message):
            nb = Neighbor(message.router_id)
            self._neighbors.append(nb)
            nb.set_address(message.router_address)
            nb.set_priority(message.router_priority)
            nb.set_designated_router(message.designated_router)
            nb.set_backup_router(message.backup_designated_router)

            self._hello_logger.log_neighbor_created(
                self.id,
                self._ip_address,
                self._port,
                nb.get_neighbor_id(),
                nb.get_neighbor_state().name,
            )
            return nb
        return False

# ELECTION

    def _run_election(self):
        """Runs the OSPF Designated Router election.
        
        Reference: https://www.rfc-editor.org/info/rfc2328/#page-75
        """
        if debug: print("Running elections..")
        self._hello_logger.log_election_started(
            self.id,
            self._ip_address,
            self._port,
        )
        # Store the current (backup) designated router for use later
        current_dr = self.get_designated_router()
        current_bdr = self.get_backup_router()
        current_state = self.get_interface_state()
        
        # List of eligible routers (in general), that is, routers in the
        # 2-Way state that have router priority != 0, plus this router 
        # (assuming this router's router priority != 0)
        valid_list = []
        thisRouter = None
        if self.get_router_priority() > 0:
            # Start with this router, saving the _ElectionMember reference for 
            # later
            thisRouter = self._ElectionMember(
                self.id,
                self._router_priority,
                self._ip_address,
                self._designated_router,
                self._backup_designated_router,
            )
            valid_list.append(thisRouter)
        
        # Iterate through neighbors, adding eligible ones
        for member in self._neighbors:
            # Skip if the state is not at least 2-Way
            if member.get_neighbor_state().value < NeighborState.TWO_WAY.value:
                if debug: print(f"Skipping neighbor {member.get_neighbor_id()} due to state < TWO_WAY")
                continue
            # Skip if the router priority indicates the neighbor does not
            # want to be a (B)DR
            if member.get_priority() == 0:
                if debug: print(f"Skipping neighbor {member.get_neighbor_id()} due to priority == 0")
                continue
            # Otherwise the neighbor is eligible, and we add it to the
            # list:
            new_entry = self._ElectionMember(member.get_neighbor_id(),
                                            member.get_priority(),
                                            member.get_address(),
                                            member.get_designated_router(),
                                            member.get_backup_router())
            if debug: print(f"Addig new entry {new_entry}")
            valid_list.append(new_entry)

        # First we try to get a backup designated router selected
        # from the list of eligible candidates:
        maybe_backup = self._elect_backup(valid_list)
        maybe_designated = self._elect_designated(valid_list)
        
        # The backup election *must* find a prospective backup router. If none
        # is found, it means there are no routers in the network that we have
        # 2-Way with AND this router itself is ineligible to be the backup.
        if maybe_backup is None and maybe_designated is None:
            self._hello_logger.log_election_failed(
                self.id,
                self._ip_address,
                self._port,
                "no eligible routers found",
            )
            raise Exception("Election error: No eligible routers found.")
            # We can think of using some other method for communicating the
            # failure later.
        
        # It is possible the DR election does not find a DR, because no router
        # has declared itself as the DR.
        if maybe_designated is None:
            # In this case we select the found backup DR as the actual DR,
            # basically "promoting" it.
            maybe_designated = maybe_backup
        
        # Check whether this router was selected as the DR through the above
        # AND that this router was NOT the DR before the calculations
        # + Same check for BDR
        if (maybe_designated is not None and (self.id == maybe_designated.router_id and current_dr != self._ip_address)) or \
            maybe_backup is not None and (self.id == maybe_backup.router_id and current_bdr != self._ip_address):
            if thisRouter is None:
                self._hello_logger.log_election_failed(
                    self.id,
                    self._ip_address,
                    self._port,
                    "this router was selected but is not eligible",
                )
                raise Exception("Election error: This router was selected as the (B)DR even though this router should not be eligible.")
            # We assign the DR/BDR IP addresses to this router's _ElectionMember
            # instance, so that in case it used to be the BDR and was elected
            # DR, it will be disqualified from the BDR selection
            thisRouter.designated_router = maybe_designated.ip_address
            thisRouter.backup_router = maybe_backup.ip_address
            maybe_backup = self._elect_backup(valid_list)
            maybe_designated = self._elect_designated(valid_list)
        
        # We now should have a designated router and backup designated router
        # selected. If we have somehow failed to find either, we assign
        # 0.0.0.0 as the DR/BDR address
        if maybe_backup is None:
            self.set_backup_router("0.0.0.0")
        else:
            self.set_backup_router(maybe_backup.ip_address)
        if maybe_designated is None:
            self.set_designated_router("0.0.0.0")
        else:
            self.set_designated_router(maybe_designated.ip_address)
        
        if self.get_designated_router() == self.get_address():
            new_state = InterfaceState.DR
        elif self.get_backup_router() == self.get_address():
            new_state = InterfaceState.BACKUP
        else:
            new_state = InterfaceState.DROTHER
        leadership_changed = (
            current_dr != self.get_designated_router()
            or current_bdr != self.get_backup_router()
        )
        self.set_interface_state(new_state, "designated-router election")
        if current_state == new_state and leadership_changed:
            self._hello_logger.log_interface_status(
                self.id,
                self._ip_address,
                self._port,
                current_state.name,
                new_state.name,
                "designated-router election changed DR/BDR",
                self.get_designated_router(),
                self.get_backup_router(),
            )
        self._hello_logger.log_election_result(
            self.id,
            self._ip_address,
            self._port,
            self.get_designated_router(),
            self.get_backup_router(),
            self.get_interface_state().name,
        )
        
    def _elect_backup(self, election_list:list[_ElectionMember])->_ElectionMember:
        """ Helper method for finding the backup designated router.
        
        Iterates through the election_list according to rules for the backup
        designated router selection for OSPFv2. 
        """
        # Note to self: This function could probably be abstracted so that
        # we don't have to perform basically the exact same checks for 
        # electing the *designated* router, but my brain isn't braining
        # enough to figure out how to do that, since the algorithms
        # check different members of the _ElectionMember objects. Don't have
        # the time to figure it out so copy paste coding GO
        
        if type(election_list) is not list:
            return None
        if len(election_list) == 0:
            return None
        # Filter out all members in the list that have declared themselves
        # as the _designated_ router
        backup_list = [member for member in election_list 
                       if member.designated_router != member.ip_address]
        elected_backup = None
        highest_prio = None
        
        for member in backup_list:
            # We use this for loop to find the member with the highest
            # router priority in case we need the information later. 
            if highest_prio is None:
                highest_prio = member
            elif highest_prio.priority < member.priority:
                highest_prio = member
            elif highest_prio.priority == member.priority:
                # Equal priorities, check router ID with higher
                # winning
                if highest_prio.router_id < member.router_id:
                    highest_prio = member
            
            # Check what the member declared as it's backup DR
            if member.backup_router == member.ip_address:
                # The router has declared itself as the backup
                if elected_backup is None:
                    # There is currently no prospective election winner,
                    # so this router declaring itself as backup gets the
                    # spot
                    elected_backup = member
                elif elected_backup.priority < member.priority:
                    # The currently prospective winner has lower priority
                    # than this router, so this router gets the spot
                    elected_backup = member
                elif elected_backup.priority == member.priority:
                    # Equal priorities, check router ID with higher
                    # winning
                    if elected_backup.router_id < member.router_id:
                        elected_backup = member
        
        if elected_backup is None:
            # The above iteration did not find a router that declares itself
            # the backup designated router. We use the alternative method:
            # Highest router priority wins (which is why we used the 
            # for loop above to find that, too)
            elected_backup = highest_prio
        
        return elected_backup
    
    def _elect_designated(self, election_list: list[_ElectionMember]) -> _ElectionMember:
        if type(election_list) is not list:
            return None
        if len(election_list) == 0:
            return None
        
        elected_router = None
        
        for member in election_list:
            # Check what the member declared as it's DR
            if member.designated_router == member.ip_address:
                # The router has declared itself as the DR
                if elected_router is None:
                    # There is currently no prospective election winner,
                    # so this router declaring itself as backup gets the
                    # spot
                    elected_router = member
                elif elected_router.priority < member.priority:
                    # The currently prospective winner has lower priority
                    # than this router, so this router gets the spot
                    elected_router = member
                elif elected_router.priority == member.priority:
                    # Equal priorities, check router ID with higher
                    # winning
                    if elected_router.router_id < member.router_id:
                        elected_router = member
        
        # It's possible that the above election loop did not find a router
        # that declares itself as the designated router, and thus no DR is
        # found. elected_router can thus be None. This is fine, and the
        # caller's problem, actually.
        return elected_router


#Methods with no use yet

    def _wait_timer_triggered(self):
        pass

    def _loop_ind(self):
        """Not used in our project"""
        pass

    def _unloop_ind(self):
        """Not used in our project"""
        pass


    def __str__(self):
        """Creates a string which contains attribute values."""
        return (
            f"ID: {self.id}\n"
            f"Interface type: {self._interface_type}\n"
            f"Interface status: {self._interface_state.name}\n"
            f"IP address: {self._ip_address}\n"
            f"IP mask: {self._ip_mask}\n"
            f"Port: {self._port}\n"
            f"Destination IP: {self._destination_ip}\n"
            f"Interval hello: {self._hello_interval}\n"
            f"Interval dead router: {self._router_dead_interval}\n"
            f"Router priority: {self._router_priority}\n"
        )

