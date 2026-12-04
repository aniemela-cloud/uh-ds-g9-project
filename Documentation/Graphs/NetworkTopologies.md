# Base Network Topologies and Node Roles

## Basic Network Architecture

The network architecture consists of similar nodes all connected to a shared multicast network. In a real OSPFv2 implementation all nodes would also have a separate connection to one or more other networks (shown with dotted line in diagram below), but these connections are not in scope for this project.

```mermaid
---
title: Network Topology
---
flowchart TB
    N1@{ "shape":"procs", "label":"Network 1"}
    N2@{ "shape":"procs", "label":"Network 2"}
    N3@{ "shape":"procs", "label":"Network 3"}
    A((Node 1))
    B((Node 2))
    C((Node 3))
    Net@{ "shape": "datastore", "label":"Broadcast network" }
    D((Node 4))
    E((Node 5))
    F((Node 6))
    N4@{ "shape":"procs", "label":"Network 4"}
    N5@{ "shape":"procs", "label":"Network 5"}
    N6@{ "shape":"procs", "label":"Network 6"}
    N1-.-A
    N2-.-B
    N3-.-C
    A---Net
    B---Net
    C---Net
    Net---D
    Net---E
    Net---F
    D-.-N4
    E-.-N5
    F-.-N6
```

_Nodes 1-6 represent nodes connected to a common broadcast or multicast network participating in the designated router and backup designated router election. Networks 1-6 represent external networks that the nodes connect to. Networks 1-6 are not in scope for the project, and only shown to represent what the real-world context of the system would be._


## Hello Messages in the Network

All nodes send Hello messages as multicast messages in the network. The Hello messages are delivered to and processed by all nodes in the network. Hello messages are used to select the Designated Router (DR) and Backup Designated Router (BDR)

```mermaid
---
title: Nodes send Hello messages as multicast
---
flowchart TB
    A((Node 1))
    B((Node 2))
    C((Node 3))
    Net@{ "shape": "datastore", "label":"Broadcast network" }
    D((Node 4))
    E((Node 5))
    F((Node 6))
    A == Hello ==> Net
    Net --> B
    Net --> C
    Net --> D 
    Net --> E
    Net --> F
```

## Adjacencies After Designated Router and Backup Designated Router Selection

Once a Designated Router (DR) and Backup Designated Router (BDR) have been selected, both the DR and the BDR create adjacencies with all the other nodes in the network. 

```mermaid
---
title: Adjacencies after DR and BDR selection
---
flowchart TB
    A((Node 1))
    B((Node 2))
    C(("Node 3 <br>[DR]"))
    %%Net@{ "shape": "datastore", "label":"Broadcast network" }
    D((Node 4))
    F((Node 6))
    E(("Node 5 <br>[BDR]"))
    C --- A
    C --- B
    C --- D
    C --- F
    A -.- E
    B -.- E
    D -.- E
    F -.- E
    C === E
```

_The normal lines represent adjacencies formed by the Designated Router, and the dashed lines represent adjacencies formed by the Backup Designated Router. The adjacency formed between the DR and the BDR is shown as a thick line._
