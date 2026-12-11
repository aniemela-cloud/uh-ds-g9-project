# Class Diagrams

The class diagrams for the system, excluding unit test classes. 

## Class Relationship Diagram

The full system class diagram with associations shown. Only some of the class members are included in this diagram to make it readable. Full information on every class is displayed in separate diagrams.

```mermaid
---
title: RouterNode diagram
---
classDiagram
  class RouterNode {
    +Integer RouterId
  }
  class NetworkInterface {
    + ~~Create~~ NetworkInterface(given_id: int) 
    + new\_interface(interface_type, ip_version, config_file, start_interface) None
    + get\_id() int
    + get\_interface\_type() InterfaceType
    + set\_interface\_state(state: InterfaceState, reason: str) bool
    + get\_interface\_state() InterfaceState
    + set\_address(ip_address: str, ip_mask: str) None
    + get\_ip\_version() int
    + get\_address() str
    + set\_port(port: int) bool
    + get\_port() int
    + set\_destination\_ip(destination: str) bool
    + get\_destination\_ip() int
    + get\_mask() str
    + set\_area\_id(area_id: int) None
    + get\_area\_id() int
    + set\_hello\_interval(hello_interval: int) bool
    + get\_hello\_interval() int
    + set\_router\_dead\_interval(router_dead_interval: int) bool
    + get\_router\_dead\_interval() int
    + set\_router\_priority(router_priority: int) bool
    + get\_router\_priority() int
    + set\_designated\_router(designated_router: str) bool
    + get\_designated\_router() str
    + set\_backup\_router(backup_router: str) bool
    + get\_backup\_router() str
    + stop\_wait\_timer() bool
    + receive\_event(interface_event, message) None
    + sayhello() None
    + sayhello2() None
    + get\_neighbor\_ids() list
    + get\_neighbors() list
    + get\_neighbor(router_id) Neighbor
    + create\_neighbor(message: HelloMessage) Neighbor
    - \_\_str\_\_() str
  }
  class Neighbor {
    + ~~Create~~ Neighbor(given_id)
    + new\_neighbor(ip_address) None
    + get\_neighbor\_id() int
    + set\_neighbor\_state(state: NeighborState) bool
    + get\_neighbor\_state() NeighborState
    + set\_address(ip_address: str) None
    + get\_address() str
    + set\_priority(priority: int) bool
    + get\_priority() int
    + set\_designated\_router(designated_router: str) bool
    + get\_designated\_router() str
    + set\_backup\_router(backup_router: str) bool
    + get\_backup\_router() str
    + set\_timer() bool
    + get\_timer() time
    + receive\_event(neighbor_event) None
    - \_hello\_received() None
    - \_two\_way\_received() None
    - \_one\_way\_received() None
    - \_kill\_neighbor() None
    - \_inactivity\_timer\_triggered() None
    - \_lower\_level\_down\_received() None
    - \_adjacency\_ok\_check() None
    - \_start() None
    - \_sequence\_number\_mismatch() None
    - \_bad\_link\_state\_request() None
    - \_negotiation\_done() None
    - \_exchange\_done() None
    - \_loading\_done() None
  }
  Enum <|-- InterfaceState
      class InterfaceState {
    + DOWN
    + LOOPBACK
    + POINTTOPOINT
    + WAITING
    + DROTHER
    + BACKUP
    + DR
  }
  Enum <|-- NeighborState
      class NeighborState {
    + DOWN
    + ATTEMPT
    + INIT
    + TWO\_WAY
    + EXSTART
    + EXCHANGE
    + LOADING
    + FULL
  }
  class HelloLogger {
    - \_log\_file
    - \_logger
    - \_ensure\_file\_handler() None
    + ~~Create~~ HelloLogger(log_file: Optional[Union[str, Path]]) None
    + log\_received\_hello(interface_address: str, interface_port: Optional[int], sender_address: tuple[str, int], message: HelloMessage) None
    + log\_ignored\_hello(interface_id: int, interface_address: str, interface_port: Optional[int], router_id: str, mismatches: list[str]) None
    + log\_sent\_hello(interface_address: str, interface_port: Optional[int], destination_address: tuple[str, Optional[int]], message: HelloMessage) None
    + log\_send\_failure(interface_id: int, interface_address: str, interface_port: Optional[int], destination_address: tuple[str, Optional[int]], error: OSError) None
    + log\_receive\_failure(interface_id: int, interface_address: str, interface_port: Optional[int], stage: str, sender_address: Optional[tuple[str, int]], error: Exception) None
    + log\_interface\_status(interface_id: int, interface_address: str, interface_port: Optional[int], previous_state: str, interface_state: str, reason: str, designated_router: str, backup_designated_router: str) None
    + log\_neighbor\_created(interface_id: int, interface_address: str, interface_port: Optional[int], neighbor_id: str, initial_state: str) None
    + log\_neighbor\_status(interface_id: int, interface_address: str, interface_port: Optional[int], neighbor_id: str, previous_state: str, neighbor_state: str, reason: str) None
    + log\_neighbor\_updated(interface_id: int, interface_address: str, interface_port: Optional[int], neighbor_id: str, changes: list[str]) None
    + log\_election\_started(interface_id: int, interface_address: str, interface_port: Optional[int]) None
    + log\_election\_result(interface_id: int, interface_address: str, interface_port: Optional[int], designated_router: str, backup_designated_router: str, interface_state: str) None
    + log\_election\_failed(interface_id: int, interface_address: str, interface_port: Optional[int], reason: str) None
  } 
  class HelloMessage {
    <<dataclass>>
    + int router\_id
    + int area\_id
    + str network\_mask
    + int hello\_interval
    + int router\_priority
    + int router\_dead\_interval
    + str designated\_router
    + str backup\_designated\_router
    + list[int] neighbors
    + int version
    + int message\_type
    + str router\_address
    + from\_interface(interface, router_id) None $
    + to\_bytes() bytes
    + from\_bytes(data: bytes) None $
  }

  class NetworkConnection {
    <<abstract>>
    + connect\_network(if_address: tuple) bool *
    + join\_multicast(multicast_addr) None *
    + check\_message() bool *
    + get\_message() tuple[tuple, bytes] *
    + send\_message(dest_address: tuple, message_bytes: bytes) None *
  }
  NetworkConnection <|-- SocketConnection
  class SocketConnection {
    + ~~Create~~ SocketConnection()
    + dispose() None
    + set\_multicast\_ttl(ttl: int) None
    + get\_multicast\_ttl() int
    + connect\_network(if_address: tuple) bool
    + connect\_network\_ex(if_address: tuple) bool
    + join\_multicast(multicast_addr: tuple) None
    + leave\_multicast() bool
    + check\_message() bool
    + get\_message() tuple[bytes, tuple]
    + send\_message(dest_address, bytes) None
  }
  Enum <|-- InterfaceType
  class InterfaceType {
    + POINTTOPOINT
    + BROADCAST
    + NBMA
    + POINTTOMULTIPOINT
    + VIRTUAL
  }
  RouterNode "1" --> "*" NetworkInterface : has
  NetworkInterface ..> "1" InterfaceState : has
  NetworkInterface "1" --> "*" Neighbor : connects to
  NetworkInterface "1" --> "1" NetworkConnection : uses
  NetworkInterface "1" --> "1" HelloMessage : sends and receives
  NetworkInterface "1" --> "1" HelloLogger : uses
  Neighbor ..> "1" NeighborState : has

```

## Individual Class Diagrams

The individual class diagrams contain the full class information for
the classes shown in the Class Relationship Diagram.

### HelloLogger

The HelloLogger class is used to log the system's state and behavior during 
execution for display and debugging purposes. The browser-based dashboard uses
the created log to display the system's state and events.

```mermaid
classDiagram
    class HelloLogger {
- \_log\_file
- \_logger
- \_\_init\_\_(log_file: Optional[Union[str, Path]]) None
- \_ensure\_file\_handler() None
+ log\_received\_hello(interface_address: str, interface_port: Optional[int], sender_address: tuple[str, int], message: HelloMessage) None
+ log\_ignored\_hello(interface_id: int, interface_address: str, interface_port: Optional[int], router_id: str, mismatches: list[str]) None
+ log\_sent\_hello(interface_address: str, interface_port: Optional[int], destination_address: tuple[str, Optional[int]], message: HelloMessage) None
+ log\_send\_failure(interface_id: int, interface_address: str, interface_port: Optional[int], destination_address: tuple[str, Optional[int]], error: OSError) None
+ log\_receive\_failure(interface_id: int, interface_address: str, interface_port: Optional[int], stage: str, sender_address: Optional[tuple[str, int]], error: Exception) None
+ log\_interface\_status(interface_id: int, interface_address: str, interface_port: Optional[int], previous_state: str, interface_state: str, reason: str, designated_router: str, backup_designated_router: str) None
+ log\_neighbor\_created(interface_id: int, interface_address: str, interface_port: Optional[int], neighbor_id: str, initial_state: str) None
+ log\_neighbor\_status(interface_id: int, interface_address: str, interface_port: Optional[int], neighbor_id: str, previous_state: str, neighbor_state: str, reason: str) None
+ log\_neighbor\_updated(interface_id: int, interface_address: str, interface_port: Optional[int], neighbor_id: str, changes: list[str]) None
+ log\_election\_started(interface_id: int, interface_address: str, interface_port: Optional[int]) None
+ log\_election\_result(interface_id: int, interface_address: str, interface_port: Optional[int], designated_router: str, backup_designated_router: str, interface_state: str) None
+ log\_election\_failed(interface_id: int, interface_address: str, interface_port: Optional[int], reason: str) None
}
```

### HelloMessage

HelloMessage encapsulates the information contained in the system's Hello
Packets, and provides methods for creating and parsing the byte-format 
packets used for communication between nodes.

```mermaid
classDiagram
    class HelloMessage {
<<dataclass>>
+ int router\_id
+ int area\_id
+ str network\_mask
+ int hello\_interval
+ int router\_priority
+ int router\_dead\_interval
+ str designated\_router
+ str backup\_designated\_router
+ list[int] neighbors
+ int version
+ int message\_type
+ str router\_address
+ from\_interface(interface, router_id) None $
+ to\_bytes() bytes
+ from\_bytes(data: bytes) None $
}
```

### NetworkConnection
Abstract superclass for connection objects for NetworkInterface.

Provides methods for connecting the object to the underlying network
and for polling for, reading, and sending messages.
```mermaid
classDiagram
    class NetworkConnection {
<<abstract>>
- \_\_init\_\_() None
+ connect\_network(if_address: tuple) bool *
+ join\_multicast(multicast_addr) None *
+ check\_message() bool *
+ get\_message() tuple[tuple, bytes] *
+ send\_message(dest_address: tuple, message_bytes: bytes) None *
}
```

### SocketConnection
Implementation of NetworkConnection using sockets. Provides methods for
joining and leaving an IP Multicast group in addition to the methods
defined in the abstract superclass NetworkConnection.

**Inherits:** [NetworkConnection](#networkconnection)
```mermaid
classDiagram
NetworkConnection <|-- SocketConnection
    class SocketConnection {
- \_sendsock
- \_multisock
- \_multicast\_ttl
- \_\_init\_\_() None
- \_\_del\_\_() None
+ dispose() None
+ set\_multicast\_ttl(ttl: int) None
+ get\_multicast\_ttl() int
+ connect\_network(if_address: tuple) bool
+ connect\_network\_ex(if_address: tuple) bool
+ join\_multicast(multicast_addr: tuple) None
+ leave\_multicast() bool
+ check\_message() bool
+ get\_message() tuple[bytes, tuple]
+ send\_message(dest_address, bytes) None
}
```

### InterfaceType
Enumeration of the possible interface types of the system. The current 
project impementation assumes a broadcast/multicast network.

**Inherits:** Enum
```mermaid
classDiagram
Enum <|-- InterfaceType
    class InterfaceType {
+ POINTTOPOINT
+ BROADCAST
+ NBMA
+ POINTTOMULTIPOINT
+ VIRTUAL
}
```

### InterfaceState
Describes the possible interface states.

**Inherits:** Enum
```mermaid
classDiagram
Enum <|-- InterfaceState
    class InterfaceState {
+ DOWN
+ LOOPBACK
+ POINTTOPOINT
+ WAITING
+ DROTHER
+ BACKUP
+ DR
}
```

### NetworkInterface

Class implementing the functionality of a network interface attached to
the node. Handles the main messaging functionality and leader and backup
election.

```mermaid
classDiagram
    class NetworkInterface {
- \_interface\_type
- \_interface\_state
- \_config\_file
- \_ip\_version
- \_ip\_address
- \_ip\_mask
- \_port
- \_destination\_ip
- \_area\_id
- \_router\_priority
- \_networkconnection
- \_hello\_interval
- \_router\_dead\_interval
- \_hello\_timer
- \_wait\_timer
- \_receive\_hello\_timer
- \_designated\_router
- \_backup\_designated\_router
- \_neighbors
- \_counter
- \_hello\_logger
- \_electionflag
- \_\_init\_\_(given_id: int) None
+ new\_interface(interface_type: int, ip_version: int, config_file: str, start_interface) None
+ get\_id() int
+ get\_interface\_type() InterfaceType
+ set\_interface\_state(state: InterfaceState, reason: str) bool
+ get\_interface\_state() InterfaceState
+ set\_address(ip_address: str, ip_mask: str) None
+ get\_ip\_version() int
+ get\_address() str
+ set\_port(port: int) bool
+ get\_port() int
+ set\_destination\_ip(destination: str) bool
+ get\_destination\_ip() int
+ get\_mask() str
+ set\_area\_id(area_id: int) None
+ get\_area\_id() int
+ set\_hello\_interval(hello_interval: int) bool
+ get\_hello\_interval() int
+ set\_router\_dead\_interval(router_dead_interval: int) bool
+ get\_router\_dead\_interval() int
+ set\_router\_priority(router_priority: int) bool
+ get\_router\_priority() int
+ set\_designated\_router(designated_router: str) bool
+ get\_designated\_router() str
+ set\_backup\_router(backup_router: str) bool
+ get\_backup\_router() str
+ stop\_wait\_timer() bool
- \_interface\_up() None
- \_interface\_down() None
+ receive\_event(interface_event, message) None
- \_hello\_config\_mismatches(message: HelloMessage) list[str]
- \_match\_config\_condition(message: HelloMessage) bool
- \_backup\_seen\_condition(message: HelloMessage) bool
- \_new\_neighbor\_condition(message: HelloMessage) bool
- \_twoway\_condition(message: HelloMessage) bool
- \_priority\_same\_condition(message) None
- \_leaders\_same\_condition(message) None
- \_conflict\_condition(message) None
- \_handle\_received\_message(message: HelloMessage) None
- \_handle\_backup\_seen(message: HelloMessage) None
- \_handle\_neighbor\_change(message: HelloMessage) bool
- \_handle\_twoway(message) None
- \_handle\_oneway(message) None
- \_handle\_neighbor\_dead() None
- \_send\_hello() None
- \_log\_receive\_failure(stage: str, sender_address, error: Exception) None
- \_poll\_hello() bool
- \_receive\_hello() None
+ sayhello() None
+ sayhello2() None
+ get\_neighbor\_ids() list
+ get\_neighbors() list
+ get\_neighbor(router_id) Neighbor
+ create\_neighbor(message: HelloMessage) Neighbor
- \_run\_election() None
- \_elect\_backup(election_list: list[_ElectionMember]) _ElectionMember
- \_elect\_designated(election_list: list[_ElectionMember]) _ElectionMember
- \_wait\_timer\_triggered() None
- \_loop\_ind() None
- \_unloop\_ind() None
- \_\_str\_\_() None
}
```

### NeighborState
Describes the possible neighbor states.


**Inherits:** Enum
```mermaid
classDiagram
Enum <|-- NeighborState
    class NeighborState {
+ DOWN
+ ATTEMPT
+ INIT
+ TWO\_WAY
+ EXSTART
+ EXCHANGE
+ LOADING
+ FULL
}
```

### Neighbor
Class containing the information of a neighbor node detected through
receiving a Hello Packet from that neighbor.

```mermaid
classDiagram
    class Neighbor {
+ neighbor\_id
- \_neighbor\_state
- \_ip\_address
- \_priority
- \_designated\_router
- \_backup\_designated\_router
- \_timer
- \_leader\_follower
- \_dd\_sequence\_number
- \_last\_received\_ddp
- \_options
- \_\_init\_\_(given_id) None
+ new\_neighbor(ip_address) None
+ get\_neighbor\_id() int
+ set\_neighbor\_state(state: NeighborState) bool
+ get\_neighbor\_state() NeighborState
+ set\_address(ip_address: str) None
+ get\_address() str
+ set\_priority(priority: int) bool
+ get\_priority() int
+ set\_designated\_router(designated_router: str) bool
+ get\_designated\_router() str
+ set\_backup\_router(backup_router: str) bool
+ get\_backup\_router() str
+ set\_timer() bool
+ get\_timer() time
+ receive\_event(neighbor_event) None
- \_hello\_received() None
- \_two\_way\_received() None
- \_one\_way\_received() None
- \_kill\_neighbor() None
- \_inactivity\_timer\_triggered() None
- \_lower\_level\_down\_received() None
- \_adjacency\_ok\_check() None
- \_start() None
- \_sequence\_number\_mismatch() None
- \_bad\_link\_state\_request() None
- \_negotiation\_done() None
- \_exchange\_done() None
- \_loading\_done() None
}
```


  
