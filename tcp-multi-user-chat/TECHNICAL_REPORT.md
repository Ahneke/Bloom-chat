# Multi-User TCP Chat Application

## Introduction and objectives

This project demonstrates TCP process-to-process communication with a threaded server and command-line clients. It provides nickname-based group messaging over a persistent TCP connection. The implementation makes TCP's byte-stream behavior explicit by framing each UTF-8 JSON message with a newline. It is intended for a controlled practical demonstration; it is not production-hardened.

## System requirements

Python 3.10 or newer; no third-party dependencies. The server listens on TCP port 5000 by default. Each client requires a reachable server IP address and port. Set `CHAT_HOST` and `CHAT_PORT` to override defaults.

## Architecture and protocol

The server binds a listening socket, accepts connections, and gives each connection a dedicated handler thread and socket. A shared lock protects connected-client and nickname sets. Each handler accumulates bytes until LF, then parses one JSON object per frame. It supports partial frames split across reads and several frames coalesced in one read. A frame is capped at 8192 bytes. Nicknames are 1–24 ASCII letters, digits, underscores, or hyphens; message text is limited to 1–2000 characters. The server logs joins, disconnects, and malformed input. The Windows graphical client is built with Tkinter and uses a background receive thread so the window remains responsive while it reads the same framed TCP protocol.

Client-to-server examples:

```json
{"type":"join","username":"alice"}
{"type":"chat","text":"Hello"}
```

Server events are `joined`, `message`, `system`, and `error`. The actual wire representation places each JSON object on one line with a trailing LF. TCP does not preserve each `send` call as a message, so the line delimiter is required for application framing.

## TCP and UDP analysis

1. **Why TCP for normal chat?** Users expect written messages to arrive reliably and in order. TCP retransmits lost bytes and delivers an ordered stream, which is suitable for ordinary text.
2. **TCP guarantees.** TCP provides connection-oriented, in-order byte delivery, retransmission of lost segments, checksum-based error detection, flow control, and congestion control while the connection remains viable. It does not promise that the remote application read, displayed, or stored a message.
3. **TCP versus UDP.** TCP has connection state and reliable ordered byte-stream delivery. UDP sends independent datagrams without a connection setup and does not guarantee delivery, ordering, duplicate suppression, or recovery. UDP retains datagram boundaries; TCP does not retain write boundaries.
4. **Reasonable UDP use.** Optional typing/presence hints or real-time media can use UDP when freshness matters more than recovering old data. Core chat text stays on TCP. A production real-time media service would require its own congestion, security, and recovery design.
5. **Lost/reordered UDP message.** The receiving application may see a gap or later sequence number; a lost datagram is not automatically resent and a later datagram can arrive first. The receiver must detect gaps if it adds sequence numbers. The included basic probe reports counts and order but does not implement application recovery.
6. **Sockets and ports.** A server listening socket binds an IP interface and port. A client socket has its own local ephemeral port and connects to the server address/port. The transport protocol plus endpoint addresses and ports distinguish simultaneous connections and route bytes to the relevant process socket.
7. **TCP client disconnect.** A graceful close normally exchanges FIN/ACK control segments and releases connection state after the close sequence. An abrupt failure may produce RST, or may only be detected later through a failed send or timeout. The server removes the peer when its handler observes EOF/error. TCP alone cannot establish whether the last application message was processed; application acknowledgments and durable storage are needed for that guarantee.

## Testing and results

The local integration check passed with three simultaneous clients, a split frame, two coalesced frames, malformed JSON recovery, and nickname reuse after disconnect. The localhost UDP comparison sent 100 messages per protocol: TCP received 100/100 in order and UDP received 100/100 in order. These are one-run localhost baseline observations only; no controlled loss was applied and no latency distribution was measured. Wireshark/tshark and Linux `tc` with an authorized Linux test network were unavailable here, so the handshake, loss/retransmission, termination capture, and flow-control experiments remain pending. Run the procedures in `docs/experiments.md` and attach real capture files and screenshots before submission.

## Cloud deployment, security, and cost

The planned cloud architecture uses an AWS EC2 Linux VM, a security group that restricts TCP 5000 to the assessor/client address range and SSH to the administrator's fixed IP, and raw TCP clients connecting to the VM's public DNS name/IP and port 5000. See `docs/experiments.md` for provisioning steps and the architecture diagram. **No cloud deployment has been performed**, and no public endpoint or cost is asserted. The deployment requires an AWS account, cost/free-tier review, spending alert, real remote-client validation, and teardown. This prototype does not use TLS, authentication, persistence, or rate limiting; it is not safe for sensitive or public chat. Do not expose it broadly. Secrets must remain outside Git.

## Limitations and conclusion

The prototype demonstrates TCP sockets, multi-client handling, newline framing, nickname checks, group broadcast, and disconnect cleanup. It does not implement private messaging, durable history, TLS, identity authentication, rate limiting, or robust production supervision. Its localhost UDP probe and written experiment procedures are not substitutes for controlled network captures and repeated measurements. Complete and attach the actual packet captures, test log, cloud endpoint, screenshots, cost estimate, and live demonstration evidence after running the practical work in an authorized environment.

## References

- IETF, RFC 9293, *Transmission Control Protocol (TCP)*.
- IETF, RFC 768, *User Datagram Protocol*.
- Python documentation, `socket` module: https://docs.python.org/3/library/socket.html
- Wireshark User's Guide: https://www.wireshark.org/docs/wsug_html_chunked/
- `tc-netem(8)` manual page for Linux network emulation.
