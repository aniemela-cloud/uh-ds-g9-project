# uh-ds-g9-project
Repository for Uni of Helsinki Distributed Systems 2026 project g9

## Project description
This project implements an OSPF-inspired designated router mechanism. 

Routers exchange Hello messages to discover neighbors, verify 
reachability, and elect a designated router (DR) 
and backup designated router (BDR). 

If the DR fails, the BDR automatically takes over to maintain network 
operation. Each router manages its own neighbor table.

## Usage:

``` $ python main.py --id 10 config_file.ini```

Router identifiers (specified with the `--id` command line parameter) must be unique in a system.

The configuration file must be found in the `config/` directory, with the format:
```INI
[network]
ip_address = 10.0.0.210  # IP address of network interface listening socket is bound to
ip_mask = 255.255.255.0 
area_id = 1
port = 65435  # Port for sending and receiving messages
destination = 224.0.2.15 # Valid IP Multicast group address
[interval] # Intervals expressed in seconds
hello = 2  # Hello message send interval
dead = 4   # Time until neighbor assumed dead
[router]
priority = 8  # Priority in DR/BDR election, higher wins
```

The values of `network.ip_mask`, `network.area_id`, `network.destination`, `interval.hello`, and `interval.dead` must match inside a system, or Hello packets are rejected.

## Unit tests:

Unit tests can be executed in the `src/` directory:

``` $ python -m unittest discover -s ./tests/ -p "*_test.py" -v```

In Windows replace the `./tests/` path reference with `.\tests\`


## Documentation

[ClassDiagram](/Documentation/Graphs/ClassDiagram.md)

[NetworkTopologies](/Documentation/Graphs/NetworkTopologies.md)

[PacketStructure](/Documentation/Graphs/PacketStructure.md)

[StateDiagrams](/Documentation/Graphs/StateDiagrams.md)

[TopLevelFlow](/Documentation/Graphs/TopLevelFlow.md)

[HelloLogExample](/Documentation/HelloLogExample.md)

## Live dashboard

The dashboard's Nodes view lists the local router and every peer seen in `logs/hello.log`, with state, address, DR/BDR, neighbor IDs, agreement, and last Hello age. Its consensus badge summarizes agreement among fresh TWO_WAY peers, and the dashboard also shows recent neighbor/election events. It refreshes the log once per second.

1. From the repository root, start the static web server in one terminal:

   ```sh
   python3 -m http.server 8000
   ```

2. Open [http://localhost:8000/dashboard.html](http://localhost:8000/dashboard.html).
3. In a separate terminal, run the router application as usual. Keep both processes running while viewing the dashboard.

The web server only serves the dashboard and log file; it does not start the router or run an election. Stop the server with `Ctrl+C`.

## Reference

RFC 2328: OSPF Version 2: [https://www.rfc-editor.org/info/rfc2328/](https://www.rfc-editor.org/info/rfc2328/)
