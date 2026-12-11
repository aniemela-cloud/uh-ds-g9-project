from abc import ABC, abstractmethod
import socket
import select
import struct

# This should probably be in a global config file, TODO LATER
MULTICAST_TTL = 2

class NetworkConnection(ABC):
    """Abstract superclass for connection objects for NetworkInterface.
    
    Provides methods for connecting the object to the underlying network
    and for polling for, reading, and sending messages.
    """
    def __init__(self):
        pass
    
    @abstractmethod
    def connect_network(self, if_address : tuple) -> bool:
        """Connect to the network on the given interface.
        
        The format of if_address depends on the underlying connection.
        Returns True if the connection was succesful, or False if the
        connection failed.
        """
    
    @abstractmethod
    def join_multicast(self, multicast_addr):
        """Join the given multicast group.
        
        The format of multicast_addr depends on the underlying connection.
        Raises an exception if any errors are encountered.
        """
    
    @abstractmethod
    def check_message(self) -> bool:
        """Checks the connection for pending messages.
        
        Returns True if there is a message that can be received using
        get_message(), or False if calling get_message() would block.
        """
    
    @abstractmethod
    def get_message(self) -> tuple[tuple, bytes]:
        """Read a message from the connection.
        
        Should only be called if check_message() indicates there is a message 
        waiting to be read. Will otherwise block until a message is received.
        
        Returns a tuple (sender_address, bytes), where the format
        of sender_address depends on the connection type. 
        """
    
    @abstractmethod
    def send_message(self, dest_address : tuple, message_bytes : bytes):
        """Sends a message consisting of given bytes to the given address.
        
        The format of if_address depends on the underlying connection.
        For IPv4 it is a tuple consisting of the destination address and port 
        number: (address, port). The address can be given as a string using
        dot notation, e.g. '192.168.1.99' (and can be a multicast address)
        """

class SocketConnection(NetworkConnection):
    
    def __init__(self):
        """Creates a new SocketConnection object.
        """        
        super().__init__()
        ### sendsock is the socket used for sending messages. It can also
        ### receive unicast messages
        self._sendsock = None
        ### multisock is the socket used for receiving multicast messages.
        self._multisock = None
        self._multicast_ttl = MULTICAST_TTL
    
    def __del__(self):
        """Destroy the SocketConnection object, closing any existing sockets.
        """        
        if self._sendsock is not None:
            self._sendsock.close()
        if self._multisock is not None:
            self._multisock.close()
    
    def dispose(self):
        """Disposes of this SocketConnection object.
        
        Intended for use in testing, this method closes the underlying socket
        object(s) if they exist and then deletes the reference(s) so that the
        destructor will not get confused and try to double-close it. 
        """
        if self._sendsock is not None:
            self._sendsock.close()
        self._sendsock = None
        if self._multisock is not None:
            self._multisock.close()
        self._multisock = None
    
    def set_multicast_ttl(self, ttl: int):
        """Sets the multicast message time to live in hops.

        The value must be set before join_multicast() is called. Changing
        the value after join_multicast() has no effect unless
        leave_multicast() followed by a new join_multicast() is called.

        Args:
            ttl (int): The multicast TTL in hops.

        Raises:
            ValueError: Raised if given value is negative.
        """  
        if ttl < 0:
            raise ValueError("Time-to-live cannot be negative.") 
        else:
            self._multicast_ttl = ttl
    
    def get_multicast_ttl(self) -> int:
        """Returns the currently set multicast message time to live.

        The returned value might not represent the value used when 
        join_multicast() was called.

        Returns:
            int: The current multicast TTL
        """        
        return self._multicast_ttl
    
    def connect_network(self, if_address: tuple) -> bool:
        """       
        Connect to the network on the given interface.
        
        The format of if_address depends on the underlying connection.
        For IPv4 it is a tuple consisting of the interface address and port 
        number: (address, port). The address can be given as a string using
        dot notation, e.g. '192.168.1.99' 

        Args:
            if_address (tuple): Tuple containing the interface address, \
            e.g. ('192.168.0.101',1234)

        Returns:
            bool: Returns True if the connection was succesful, or False
              if the connection failed.

        """
        # wrap connect_network_ex in a try-catch
        try:
            self.connect_network_ex(if_address)
        except Exception:
            return False
        return True
    
    def connect_network_ex(self, if_address: tuple):
        """Connect to the network on the given interface, throwing an 
        exception from the underlying socket methods if they fail.
        
        Functions otherwise like connect_network().

        Args:
            if_address (tuple): Tuple containing the interface address, \
            e.g. ('192.168.0.101',1234)

        Raises:
            OSError: Raised if connecting to the network fails.
        """
        self._sendsock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self._sendsock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._sendsock.bind(if_address)
    
    def join_multicast(self, multicast_addr:tuple):
        """Join the specified multicast group.
        
        For IPv4, multicast_addr should be a a tuple consisting of a string
        representation of a multicast group address using dot notation, 
        e.g. '224.1.1.1', followed by the port to listen on.
        A multicast group should only be joined after calling 
        connect_network(). 

        Raises an exception if the underlying socket has not been connected,
        or if there is an error joining the multicast group. To switch
        multicast groups, first call leave_multicast() to leave the
        previous group before calling join_multicast() with the new 
        group address.

        Args:
            multicast_address (tuple[str,int]): Tuple containing the \
            multicast address, e.g. ('224.0.2.15',1234)
        
        Raises:
            Exception: Raised if join_multicast() called without first \
            calling connect_network(), or if two calls to join_multicast()\
            are made without calling leave_multicast() in between.
            OSException: Raised if socket errors occur.

        """
        if self._sendsock is None:
            raise Exception(
                "Attempted to join multicast group without \
connecting first on SocketConnection.") # Throw some error
            return
        if self._multisock is not None:
            # We've joined a multicast group previously. Fail noisily.
            raise Exception("Attempted to join a multicast group twice. Use\
leave_multicast() before attempting a second join.")
        # Create the multicast receiver socket
        self._multisock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        # Set reuseaddr on so that we can have multiple processes joining
        # the same multicast group. 
        self._multisock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        # We bind to the multicast address. 
        self._multisock.bind(('',multicast_addr[1]))
        multi_addr_bytes = socket.inet_aton(multicast_addr[0])
        print(self._multisock)
        # Pack the byte representation addresses into a struct, and add that
        # this socket should handle messages in this group that come to any
        # interface.
        # See https://manpages.debian.org/trixie/manpages/ip.7.en.html#IP_ADD_MEMBERSHIP
        # for further information.
        opt_struct = struct.pack('4sl', multi_addr_bytes, socket.INADDR_ANY)
        self._multisock.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP, 
                              opt_struct)
        # We'll probably be sending to the multicast group, too, so we'll set
        # this socket's MULTICAST_TTL to limit how far our multicast messages
        # travel. 
        self._sendsock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 
                              self.get_multicast_ttl())
        self._sendsock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_LOOP,
                                  0)
    
    def leave_multicast(self) -> bool:
        """Leaves the multicast group if one has been joined.
        
        Returns:
            bool: True if a multicast group was joined, or False if this\
            SocketConnection was not a member of any multicast group.
        """
        if self._multisock is not None:
            self._multisock.close()
            self._multisock = None
            return True
        else:
            return False
    
    def check_message(self) -> bool:
        """Checks the connection for pending messages. 

        If a multicast group has been joined, will also check the multicast
        group for received messages.
        
        Returns:
            bool: True if there is a message that can be received using\
        get_message(), or False if calling get_message() would block.

        Raises:
            Exception: If the underlying socket has not been connected, or\
            there is a socket error checking for pending messages.
        """
        if self._sendsock is None:
            raise Exception("Attempted to check message without connecting \
first on SocketConnection.") # Throw some error
            return
        socklist = [self._sendsock]
        if self._multisock is not None:
            socklist.append(self._multisock)
        # use select.select() to check if our sock is ready for reading
        # timeout value of 0 polls instead of blocking. 
        s_result = select.select(socklist,[],[],0)
        if s_result is None or type(s_result) is not tuple:
            raise Exception(
                "Got a malformed result when using select on socket")
        # If the sock is ready for reading, it will be included
        # in the list that is the first member of the 3-tuple returned
        # by select.select()
        if len(s_result[0]) > 0:
            return True
        else:
            return False
    
    def get_message(self) -> tuple[bytes, tuple]:
        """Read a message from the connection.
        
        Returns:
            tuple[bytes, tuple]: where 'bytes' contains the received message\
            as bytes, and 'tuple' contains the sender's address (for \
            IPv4 the tuple format is (ip_address:str, port:int)). Returns\
            None if there is no message ready to be read.
        Raises:
            Exception: Raised if the underlying socket has not been \
            connected, or if there is an error in receiving the message.
        """
        if self._sendsock is None:
            raise Exception("Attempted to get message without connecting \
first on SocketConnection.") # Throw some error
            return
        
        # We need to get Fancy(tm) since we now have two sockets that might
        # get messages. 
        # We basically use the same logic that is in check_message() to see
        # what sockets might have messages for us. 
        socklist = [self._sendsock]
        if self._multisock is not None:
            socklist.append(self._multisock)
        # use select.select() to check if our sock is ready for reading
        # timeout value of 0 polls instead of blocking. 
        s_result = select.select(socklist,[],[],0)
        # Crash out if we do not get a proper result. 
        if s_result is None or type(s_result) is not tuple:
            raise Exception(
                "Got a malformed result when using select on socket")
        
        # Now see if there are any sockets ready for reading:
        if len(s_result[0]) > 0:
            # There is. If there are multiple, we pick the first one!
            # Because we're lazy.
            readysocket = s_result[0][0]
        else:
            return None
        # This is an ugly maximum size for a recv() call, but Python thankfully
        # will only allocate and return the amount of bytes that were actually 
        # present in the datagram, and not a bunch of 0's. I think. I hope.
        # Magic number pulled from Wikipedia: 
        # (65,535 bytes − 8-byte UDP header − 20-byte IP header).
        msg_tuple = readysocket.recvfrom(65507)
        if msg_tuple is None or type(msg_tuple) is not tuple:
            raise Exception(
                "Got a malformed result when using recvfrom on socket.")
        if len(msg_tuple[0]) == 0:
            raise Exception(
                "Calling recvfrom on socket read 0 bytes. Socket likely dead.")
        return msg_tuple
    
    def send_message(self, dest_address: tuple, bytes: bytes):
        """Sends a message consisting of given bytes to the given address.
        
        Args:
            dest_address (tuple): The destination address. For IPv4 it is a\
            tuple consisting of the destination address and port number:\
            (address, port). The address is given as a string using\
            dot notation, e.g. '192.168.1.99' (and can be a multicast address) 
 
            bytes (bytes): The message to send

        Raises:
            Exception: Raises an exception if the underlying socket has not been connected.

                
        """
        if self._sendsock is None:
            raise Exception("Attempted to send message without connecting \
first on SocketConnection.") # Throw some error
            return
        self._sendsock.sendto(bytes, dest_address)
        pass
