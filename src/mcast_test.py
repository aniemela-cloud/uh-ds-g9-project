# Test tool for SocketConnection() multicast.
# Run "python mcast_test.py -h" for help.

from modules.router_connection import SocketConnection
from argparse import ArgumentParser
import time

parser = ArgumentParser(description="Test tool for SocketConnection() multicast.")
parser.add_argument('mode', help="Mode, either send or receive")
parser.add_argument('local_address', help="Local interface address and port, e.g. 10.0.2.15:6067")
parser.add_argument('mc_address', help="Multicast address as e.g. 224.0.0.1:6066")
parser.add_argument('-s','--send_delay', help="Delay in seconds between re-sending the message", type=int, default=10)
parser.add_argument('-n','--send_amount', help="Number of messages to send. 0 for infinite.", type=int, default=10)
parser.add_argument('-t','--timeout', help="Maximum time to wait for a message before exiting. 0 for infinite.", type=int, default=60)

args = parser.parse_args()

myconnection = SocketConnection()
multicast_addr = args.mc_address.split(':')
if(len(multicast_addr) < 2):
    print(f"{__file__}: The multicast address must be specified as e.g. 224.0.0.1:6066")
    exit(1)
local_addr = args.local_address.split(':')
if(len(local_addr) < 2):
    print(f"{__file__}: The local address must be specified as e.g. 10.0.2.15:6067")
    exit(1)
send_delay = args.send_delay
timeout = args.timeout
amount = args.send_amount
print(f"SocketConnection connecting to {local_addr[0]}:{local_addr[1]} and joining {multicast_addr[0]}:{multicast_addr[1]}")
myconnection.connect_network((local_addr[0], int(local_addr[1])))
myconnection.join_multicast((multicast_addr[0], int(multicast_addr[1])))
match args.mode:
    case "send":
        counter = 0
        while amount == 0 or counter < amount:
            counter += 1
            print(f"Sending to {multicast_addr[0]}:{multicast_addr[1]}.")
            myconnection.send_message((multicast_addr[0],int(multicast_addr[1])),f"Hello from {local_addr[0]}:{local_addr[1]} at {time.asctime()}".encode())
            if send_delay > 0:
                print(f"Sleeping for {send_delay}...")
                time.sleep(send_delay)
    case "receive":
        timestamp = time.monotonic()
        while timeout == 0 or time.monotonic() - timestamp < timeout:
            if myconnection.check_message():
                print(myconnection.get_message())
            else:
                time.sleep(1)
        print(f"Receiving: {timeout} seconds have elapsed. Exiting...")  
        
    case _:
        print(f"{__file__}: Mode has to be either send or receive")
        exit(1)