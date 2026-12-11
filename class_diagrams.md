## HelloLogger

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

## HelloMessage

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

## NetworkConnection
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

## SocketConnection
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

## InterfaceType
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

## InterfaceState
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

## NetworkInterface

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

## NeighborState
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

## Neighbor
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

# TestHelloLogger
No documentation provided.


**Inherits:** unittest.TestCase
```mermaid
classDiagram
unittest.TestCase <|-- TestHelloLogger
    class TestHelloLogger {
+ setUp() None
+ tearDown() None
+ test\_received\_hello\_records\_timestamp\_source\_and\_packet\_fields() None
+ test\_sent\_hello\_records\_local\_and\_destination\_endpoints() None
+ test\_neighbor\_creation\_and\_state\_change\_are\_recorded() None
+ test\_rejection\_failures\_neighbor\_updates\_and\_elections\_are\_recorded() None
+ test\_interface\_status\_records\_role\_and\_leaders() None
+ test\_interface\_state\_change\_logs\_status() None
+ test\_same\_interface\_state\_does\_not\_log\_status() None
+ test\_invalid\_interface\_state\_does\_not\_log\_status() None
+ test\_send\_oserror\_is\_logged\_and\_reraised() None
+ test\_receive\_oserror\_is\_logged\_and\_reraised() None
+ test\_decode\_error\_is\_logged\_and\_reraised() None
+ test\_interface\_poll\_oserror\_is\_logged\_and\_reraised() None
+ test\_neighbor\_data\_updates\_log\_only\_changed\_values() None
+ test\_unchanged\_neighbor\_data\_is\_not\_logged() None
+ test\_election\_logs\_start\_and\_result() None
+ test\_failed\_election\_is\_logged\_and\_error\_is\_reraised() None
+ test\_receive\_hello\_logs\_decoded\_packet\_and\_network\_source() None
+ test\_non\_hello\_message\_is\_logged\_but\_not\_dispatched() None
+ test\_send\_hello\_logs\_packet\_after\_sending() None
+ test\_received\_hello\_logs\_neighbor\_creation\_and\_state\_change() None
+ test\_mismatched\_hello\_configuration\_is\_logged\_without\_creating\_neighbor() None
}
```

# TestHelloMessage
No documentation provided.


**Inherits:** unittest.TestCase
```mermaid
classDiagram
unittest.TestCase <|-- TestHelloMessage
    class TestHelloMessage {
+ setUp() None
+ test\_from\_interface\_copies\_expected\_values() None
+ test\_from\_interface\_copies\_dr\_and\_bdr() None
+ test\_from\_interface\_copies\_neighbor\_ids() None
}
```

# TestHelloEncoding
No documentation provided.


**Inherits:** unittest.TestCase
```mermaid
classDiagram
unittest.TestCase <|-- TestHelloEncoding
    class TestHelloEncoding {
+ test\_round\_trip\_with\_neighbors() None
}
```

# TestRouterSocketConnection_BeforeConnection
No documentation provided.


**Inherits:** unittest.TestCase
```mermaid
classDiagram
unittest.TestCase <|-- TestRouterSocketConnection_BeforeConnection
    class TestRouterSocketConnection_BeforeConnection {
+ setUp() None
+ tearDown() None
+ test\_valid\_address() None
+ test\_invalid\_address() None
+ test\_unconnected\_check() None
+ test\_unconnected\_read() None
+ test\_unconnected\_send() None
}
```

# TestRouterSocketConnection_AfterConnection
No documentation provided.


**Inherits:** unittest.TestCase
```mermaid
classDiagram
unittest.TestCase <|-- TestRouterSocketConnection_AfterConnection
    class TestRouterSocketConnection_AfterConnection {
+ setUp() None
+ tearDown() None
+ test\_connected\_check() None
+ test\_connected\_send() None
}
```

# TestRouterSocketConnection_Bidirectional
No documentation provided.


**Inherits:** unittest.TestCase
```mermaid
classDiagram
unittest.TestCase <|-- TestRouterSocketConnection_Bidirectional
    class TestRouterSocketConnection_Bidirectional {
+ setUp() None
+ tearDown() None
+ test\_message\_received() None
}
```

# TestRouterSocketConnection_Multicast
No documentation provided.


**Inherits:** unittest.TestCase
```mermaid
classDiagram
unittest.TestCase <|-- TestRouterSocketConnection_Multicast
    class TestRouterSocketConnection_Multicast {
}
```

# TestElection_SubElections
No documentation provided.


**Inherits:** unittest.TestCase
```mermaid
classDiagram
unittest.TestCase <|-- TestElection_SubElections
    class TestElection_SubElections {
+ setUp() None
+ tearDown() None
+ test\_backup\_election\_none\_declared() None
+ test\_backup\_election\_one\_declared() None
+ test\_backup\_election\_two\_declared() None
+ test\_designated\_election\_none\_declared() None
+ test\_designated\_election\_one\_declared() None
+ test\_designated\_election\_two\_declared() None
+ test\_backup\_high\_priority\_designated() None
}
```

# TestElection_FullElections
No documentation provided.


**Inherits:** unittest.TestCase
```mermaid
classDiagram
unittest.TestCase <|-- TestElection_FullElections
    class TestElection_FullElections {
+ setUp() None
+ tearDown() None
+ test\_election\_has\_results() None
+ test\_this\_router\_elected\_as\_dr\_but\_not\_bdr() None
+ test\_election\_result\_two\_rounds\_different\_dr\_and\_bdr() None
}
```

# TestRouterInterface
No documentation provided.


**Inherits:** unittest.TestCase
```mermaid
classDiagram
unittest.TestCase <|-- TestRouterInterface
    class TestRouterInterface {
+ setUp() None
+ test\_invalid\_id() None
+ test\_valid\_new\_interface() None
+ test\_valid\_state() None
+ test\_invalid\_state() None
+ test\_valid\_set\_address() None
+ test\_invalid\_set\_address() None
+ test\_invalid\_hello\_interval() None
+ test\_invalid\_dead\_interval() None
+ test\_invalid\_router\_priority() None
+ test\_invalid\_area\_id() None
+ test\_valid\_designated\_router() None
+ test\_ivalid\_designated\_router() None
+ test\_valid\_backup\_router() None
+ test\_ivalid\_backup\_router() None
+ test\_match\_config\_condition() None
+ test\_dr\_backup\_seen\_condition() None
+ test\_bdr\_backup\_seen\_condition() None
+ test\_bdr\_backup\_seen\_not\_waiting\_condition() None
+ test\_new\_neighbor\_condition() None
+ test\_not\_new\_neighbor\_condition() None
+ test\_empty\_new\_neighbor\_condition() None
+ test\_ok\_twoway\_condition() None
+ test\_nok\_twoway\_condition() None
+ test\_priority\_same\_condition() None
+ test\_leaders\_same\_condition() None
+ test\_not\_conflict\_condition() None
+ test\_is\_conflict\_condition() None
+ test\_handle\_received\_message() None
+ test\_handle\_backup\_seen() None
+ test\_handle\_twoway() None
+ test\_handle\_neighbor\_change() None
+ test\_handle\_neighbor\_dead() None
}
```

# TestNeighbor
No documentation provided.


**Inherits:** unittest.TestCase
```mermaid
classDiagram
unittest.TestCase <|-- TestNeighbor
    class TestNeighbor {
+ setUp() None
+ test\_invalid\_id() None
+ test\_valid\_new\_neighbor() None
+ test\_valid\_state() None
+ test\_invalid\_state() None
}
```
