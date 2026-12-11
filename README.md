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

## Hello log metrics

Generate a JSON report from the default log (or pass another log path):

```sh
python3 src/hello_metrics.py > metrics.json
python3 src/hello_metrics.py logs/hello.log.example > metrics-example.json
```

The report includes the observed time span, event counts, received Hellos by
router, neighbor timeouts, and the number of unparsed lines. Received Hellos
include packets later logged as ignored; election results count every recorded
result, not just changes of DR or BDR. These are observations from this log,
not estimates of packet loss or network-wide totals. The log may contain
multiple runs, and the report covers all recognized records in the file.

`election_performance` reports samples, their mean in seconds, and unavailable
event counts for:

- **Election convergence:** from a neighbor entering or leaving TWO_WAY to the
  first local election result for which all locally known TWO_WAY peers have
  subsequently sent fresh Hellos advertising the same DR and BDR. A later
  membership change before agreement makes the earlier event unavailable.
- **Failure detection:** from the last accepted Hello from a neighbor to its
  logged dead-interval timeout.
- **Backup takeover:** from a logged timeout of the current DR to the first
  subsequent local election result selecting a replacement DR, when that
  replacement is the previous BDR.

Samples only reflect this log's local view; they do not prove network-wide or
lasting agreement. Partial logs, missing Hello messages, and incomplete events
may prevent measurement. An unavailable count records events that could not be
measured, and a null mean means there were no samples. Ignored Hellos are
excluded. Timestamps have one-second precision, so zero seconds means events
were logged in the same second, not that they were instantaneous.

## Reference

RFC 2328: OSPF Version 2: [https://www.rfc-editor.org/info/rfc2328/](https://www.rfc-editor.org/info/rfc2328/)
