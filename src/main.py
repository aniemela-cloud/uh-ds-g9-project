import time
from modules.router_interface import NetworkInterface
from argparse import ArgumentParser

parser = ArgumentParser(description="DistSys project G9 node")
parser.add_argument('-i','--id',type=int,default=1,help="Router ID for this node")
parser.add_argument('config',default="config1.ini",type=str,help="The name of the config file found in the config directory, e.g. 'config1.ini'")

args = parser.parse_args()
print(f"Starting node with router id {args.id} using config {args.config}")
net_if = NetworkInterface(args.id) #Give an unique id
config_file = args.config
net_if.new_interface(2, 4, config_file, True) #interface_type, ip_version, config_file
#net_if._interface_up()

#Option 1: For testing that Hello messaging loops for 1 minute:
#time.sleep(60)

#Option 2: test looping until keyboard interrupt:
# try:
#    while True:
#        pass
# except KeyboardInterrupt:
#    net_if._interface_down()

#Test that interface is up and has values:
#net_if.sayhello()
#print(net_if)
