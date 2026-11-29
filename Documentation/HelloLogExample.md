# Hello Log Example

These are illustrative examples, **not records from an actual run**. The
`192.0.2.x` addresses are reserved for documentation examples. The logger
appends records to `logs/hello.log` when events occur.

## Interface and Hello messages

```text
2026-11-28T21:45:00+0200 Interface 1 (192.0.2.1:65435) state=DOWN->WAITING reason=network connection established designated_router=0.0.0.0 backup_designated_router=0.0.0.0
2026-11-28T21:45:04+0200 Interface 1 (192.0.2.1:65435) state=WAITING->DROTHER reason=wait timer expired designated_router=0.0.0.0 backup_designated_router=0.0.0.0
2026-11-28T21:45:05+0200 Received Hello on interface 192.0.2.1:65435 from 192.0.2.2:65435 router_id=192.0.2.2 area_id=1 network_mask=255.255.255.0 hello_interval=2 dead_interval=4 priority=8 designated_router=0.0.0.0 backup_designated_router=0.0.0.0 neighbors=192.0.2.1
2026-11-28T21:45:05+0200 Created neighbor id=192.0.2.2 interface=1 (192.0.2.1:65435) state=INIT
2026-11-28T21:45:05+0200 Neighbor id=192.0.2.2 interface=1 (192.0.2.1:65435) state=INIT->TWO_WAY reason=received Hello lists this interface as a neighbor
2026-11-28T21:45:05+0200 Updated neighbor id=192.0.2.2 interface=1 (192.0.2.1:65435) changes=priority=0->8
2026-11-28T21:45:06+0200 Sent Hello on interface 192.0.2.1:65435 to 224.0.0.5:65435 router_id=1 area_id=1 network_mask=255.255.255.0 hello_interval=2 dead_interval=4 priority=9 designated_router=0.0.0.0 backup_designated_router=0.0.0.0 neighbors=192.0.2.2
```

The sent `router_id` is the interface's integer ID in the current
implementation; a decoded incoming packet shows its router ID as an IP address.
The wait-timer transition shown above occurs with the current debug setting.

## Election

These are separate examples of the format when `_run_election()` is invoked.
The current runtime does **not** call it automatically, so election entries
should not be expected during normal execution.

```text
2026-11-28T21:45:04+0200 Starting DR/BDR election on interface 1 (192.0.2.1:65435)
2026-11-28T21:45:04+0200 Interface 1 (192.0.2.1:65435) state=DROTHER->DR reason=designated-router election designated_router=192.0.2.1 backup_designated_router=192.0.2.2
2026-11-28T21:45:04+0200 Election result on interface 1 (192.0.2.1:65435) designated_router=192.0.2.1 backup_designated_router=192.0.2.2 state=DR
```

An election with no eligible routers instead logs a failure and raises an error:

```text
2026-11-28T21:45:10+0200 Starting DR/BDR election on interface 1 (192.0.2.1:65435)
2026-11-28T21:45:10+0200 Election failed on interface 1 (192.0.2.1:65435) reason=no eligible routers found
```

## Ignored Hellos and failures

A successfully decoded Hello is logged before its configuration is checked.
For example, a mismatched interval produces both records:

```text
2026-11-28T21:45:07+0200 Received Hello on interface 192.0.2.1:65435 from 192.0.2.3:65435 router_id=192.0.2.3 area_id=1 network_mask=255.255.255.0 hello_interval=10 dead_interval=4 priority=8 designated_router=0.0.0.0 backup_designated_router=0.0.0.0 neighbors=-
2026-11-28T21:45:07+0200 Ignored Hello on interface 1 (192.0.2.1:65435) router_id=192.0.2.3 mismatches=hello_interval expected=2 received=10
```

Send and receive errors are logged and then re-raised. The following are
independent examples; a failed decode has no received-Hello entry:

```text
2026-11-28T21:45:08+0200 Failed to send Hello on interface 1 (192.0.2.1:65435) to 224.0.2.15:65435 error=Network is unreachable
2026-11-28T21:45:09+0200 Failed to receive Hello on interface 1 (192.0.2.1:65435) stage=decode from=192.0.2.3:65435 error=Invalid packet checksum
```
