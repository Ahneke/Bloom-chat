# Practical experiments and AWS deployment

## Packet capture plan

Use a Linux test VM or a machine/network you own or are authorized to test. Capture only test traffic; use dummy messages and never include credentials. In Wireshark capture on the test interface with `tcp.port == 5000` (and `udp.port == 5001` for the comparison). Export the capture as `.pcapng` and annotate packet numbers, endpoints, flags, sequence/acknowledgment values, and observation time. Record host OS, interface, RTT, rate, loss profile, repetitions, and commands with each result.

### 1. Three-way handshake

Start `python server.py`, begin capture, connect with `python client.py alice`, then stop capture. Filter `tcp.port == 5000`. Identify SYN, SYN-ACK, ACK; record source/destination IP and ephemeral/listening ports. Relative sequence numbers are Wireshark display values; note whether relative numbering is enabled. The three packets establish TCP state and synchronize initial sequence numbers.

### 2. Controlled loss and retransmission

On an isolated Linux test namespace or disposable VM only, add a controlled egress loss profile, for example `sudo tc qdisc add dev lo root netem loss 2%`; capture while sending a large numbered stream and repeat the same baseline without netem. Loopback qdisc behavior varies; a dedicated veth pair/network namespace is preferred. Remove the profile with `sudo tc qdisc del dev lo root` (or delete it from the exact test interface). Never apply shaping to a shared/production interface. Look for duplicate ACKs, retransmission flags, sequence gaps filled later, and recovery delay. TCP retransmits missing data; captures alone do not prove application processing.

### 3. Graceful versus abrupt close

For graceful close enter `/quit` or send EOF; capture FIN/ACK exchange and confirm the server logs removal. For abrupt close terminate the client process (on Linux `kill -9 <client-pid>`); inspect whether the peer observes RST immediately or a later timeout, which depends on kernel state and whether unread data existed. Reconnect with the same nickname after cleanup. Do not promise that every abrupt termination yields a visible RST.

### 4. Flow control, latency, throughput

Measure at least 30 request/reply rounds and a fixed-size transfer under two documented conditions (baseline and a controlled bandwidth/latency profile). Record median and p95 RTT, application payload bytes / elapsed seconds, sample count, and profile. Inspect advertised receive-window values and window scaling in the handshake; a small advertised window can constrain in-flight data. Explain that localhost results are not cloud performance estimates.

## TCP versus UDP measurement

Run `python udp_compare.py` on an unshaped localhost baseline. It sends 100 numbered messages with each protocol and reports counts and ordering. Repeat with controlled loss using a veth pair/network namespace and `tc netem` on the path; record actual results rather than filling in expected values. Use at least five runs per condition and report each run plus median latency if instrumented. The starter script does not inject loss, calculate RTT distributions, or prove UDP loss under the baseline; extend it for the assigned controlled-loss measurements. TCP's successful localhost count does not establish internet reliability. UDP application code could add sequencing/retry, but the basic probe does not.

| Condition | Protocol | Sent | Received | Missing | In order | Median RTT | Commands / notes |
|---|---|---:|---:|---:|---|---:|---|
| localhost baseline | TCP | Fill after run | | | | | `python udp_compare.py` |
| localhost baseline | UDP | Fill after run | | | | | `python udp_compare.py` |
| controlled loss (profile: ___) | TCP | | | | | | Include exact `tc` setup |
| controlled loss (profile: ___) | UDP | | | | | | Include exact `tc` setup |

## Security and cost

This starter service has no TLS, user authentication, persistence, or abuse controls. Keep it on a private test network until TLS and authentication are added. For a demonstration deployment, permit only the selected chat port from the assessor/client IP range; restrict SSH to your own IP and use key-based access. Do not commit SSH keys or cloud credentials. Assign a spending alert and confirm current provider pricing/free-tier eligibility in the account before creating resources. Cost depends on region, instance class, storage, public IPv4, traffic, and free-tier eligibility; estimate from the selected region's live pricing calculator and record the assumptions. Stop/terminate the VM and remove unused disks, addresses, and firewall rules after assessment.

## AWS EC2 deployment outline (requires your AWS account)

1. Check current free-tier eligibility and regional prices, set a billing alert, and choose a small Linux instance in a region near the assessor.
2. Create an EC2 security group: TCP 22 from your fixed administrator IP only; TCP 5000 from assessor/client IPs only. Avoid `0.0.0.0/0` for SSH. Add no inbound rules for unused services.
3. Launch the instance with a new key pair stored outside the repository. Update the system packages. Install Python 3.
4. Copy `server.py` to the VM over SSH/SCP. Start with `CHAT_PORT=5000 python3 server.py` inside a persistent terminal or configure a systemd service after reviewing its user and paths.
5. Provide the instance public DNS/IP and port 5000 to clients; set `CHAT_HOST` to that host and `CHAT_PORT=5000`. A raw TCP service does not have an HTTP URL.
6. Verify two remote clients can exchange messages, then reconnect and test disconnect cleanup. Capture evidence with dummy messages and hide public identifiers if the report is shared.
7. Stop or terminate the instance after assessment and remove unattached storage, elastic IPs, and temporary security-group rules. Record cleanup.

The deployment is not performed by this package. Complete steps in the account, then add verified hostname/IP, region, instance type, date, screenshots, and actual cost estimate to the report. Do not claim deployment until verified.

## Architecture diagram

```mermaid
flowchart LR
  A[Client A\nTCP socket] -->|TCP 5000\nJSON lines| E[Cloud security group\nallow client IPs]
  B[Client B\nTCP socket] -->|TCP 5000\nJSON lines| E
  E --> C[EC2 Linux VM\nPython threaded chat server]
  C -->|broadcast to connected sockets| A
  C -->|broadcast to connected sockets| B
```
