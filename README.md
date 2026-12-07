# uh-ds-g9-project
Repository for Uni of Helsinki Distributed Systems 2026 project g9

## Project description
This project implements an OSPF-inspired designated router mechanism. 

Routers exchange Hello messages to discover neighbors, verify 
reachability, and elect a designated router (DR) 
and backup designated router (BDR). 

If the DR fails, the BDR automatically takes over to maintain network 
operation. Each router manages its own neighbor table.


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
