# Multi-user TCP chat

Educational threaded chat server using TCP and newline-delimited JSON. The server supports multiple clients, unique validated nicknames, group messages, reconnects, per-client receive buffers, and logs lifecycle/error events. The newline is the application message boundary; TCP itself supplies an ordered byte stream.

## Run locally

Requires Python 3.10+ and no third-party packages.

```sh
python server.py
# In two or more other terminals:
python client.py alice
python client.py bob
```

Configure with `CHAT_HOST` and `CHAT_PORT` (defaults `0.0.0.0` and `5000`). Do not expose the port to the public internet without adding TLS, authentication, rate limits, and a restrictive firewall. This teaching implementation sends chat content in cleartext.

## Protocol

Each UTF-8 JSON object occupies one line, terminated by LF (`\n`). A client first sends `{"type":"join","username":"alice"}\n`, then `{"type":"chat","text":"Hello"}\n`. Server messages have type `joined`, `message`, `system`, or `error`. Nicknames match `[A-Za-z0-9_-]{1,24}`; chat text is limited to 1–2000 characters; a frame is limited to 8192 bytes. The receiver buffers partial reads and drains all complete lines, covering split and coalesced TCP reads.

## TCP and UDP

TCP is appropriate for chat text because ordered, reliable delivery and retransmission are generally preferable to silently missing or reordered messages. TCP provides a connection-oriented byte stream, in-order delivery, checksum-based corruption detection, flow control, congestion control, and retransmission. It does not preserve application write boundaries; the application adds newline framing. TCP cannot guarantee a message reached or was processed by the remote application after a connection failure unless an application-level acknowledgment and persistence scheme is added.

UDP is connectionless and preserves datagram boundaries, but does not guarantee delivery, order, duplicate suppression, or retransmission. It can fit latency-sensitive optional signals such as transient typing indicators or voice/video media, where stale data may be less useful than timely data. The included `udp_compare.py` compares 100 localhost messages at baseline. Run it with `python udp_compare.py`; for a network loss experiment see `docs/experiments.md`. Localhost results do not generalize to a WAN.

Sockets identify process communication endpoints. An IP address routes to a host; a transport protocol plus local/remote IP and port pair identifies a connection. A listening socket binds a host/port; accept returns a distinct connected socket per client.

## Experiments and deployment

See `docs/experiments.md` for reproducible Wireshark and Linux `tc netem` procedures, result tables, interpretation limits, and AWS deployment steps. Save actual captures, measured values, cloud identifiers, and screenshots only after performing those steps; the repository does not claim results that have not been observed.

## Windows desktop app

Double-click `run_chat_app.bat` to start the local server and open the graphical chat window. For one computer, connect to `127.0.0.1` on port `5000`. Double-click `chat_app.pyw` to open another client window, or run it from PowerShell with `pyw chat_app.pyw`. If the server is already running in another PowerShell window, open `chat_app.pyw` directly instead of starting a second server. To connect from a different computer, enter the server computer's IP address and allow inbound TCP port 5000 in its firewall. This prototype does not encrypt chat traffic. The desktop window uses Python's built-in Tkinter library and the existing JSON-over-TCP protocol.

