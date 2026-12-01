# Test log

Status: local checks run on 2026-11-27 using the bundled Python 3.12 runtime. Packet-capture and cloud tests remain pending. No outcomes are fabricated.

| Test | Procedure | Expected check | Actual result / evidence |
|---|---|---|---|
| Two simultaneous clients | Included in three-client smoke test | Both clients receive group messages | PASS within three-client broadcast test |
| Three simultaneous clients | `python tests/smoke_test.py` | All connected clients receive group messages | PASS |
| Reconnect | Disconnect carol and reconnect with same nickname | Cleanup releases nickname | PASS |
| Duplicate nickname | Connect second client with an in-use name | Error returned; server remains running | Pending |
| Malformed JSON | Send bad frame, then valid frame | Error returned; server continues | PASS |
| Split frame | Send one JSON line in multiple TCP writes | One complete message handled after LF arrives | PASS |
| Coalesced frames | Send two JSON lines in one TCP write | Both lines handled | PASS |
| Oversized frame | Send more than 8192 bytes without LF | Error and connection cleanup | Pending |
| Graceful close | Client `/quit`; inspect capture/log | FIN/ACK observed if captured; peer removed | Pending |
| Abrupt close | Kill client process; inspect capture/log | RST or later failure detection; peer removed | Pending |
| TCP handshake/loss/window | Wireshark and authorized controlled test | Record flags, endpoints, retransmissions, window | Pending; attach pcapng |
| UDP comparison baseline | `python udp_compare.py` | Record sent/received/order and conditions | TCP 100/100 in order; UDP 100/100 in order; localhost, one run, no injected loss; latency not measured |
| Controlled-loss comparison | Linux isolated test path with `tc netem` | Record counts, order, latency, recovery | Pending |
| Cloud access | Deploy then connect two remote clients | Bidirectional chat; record hostname/IP and port | Pending; requires cloud account |
