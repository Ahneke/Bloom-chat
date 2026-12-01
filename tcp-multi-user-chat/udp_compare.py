"""Reproducible localhost TCP/UDP baseline comparison; not a substitute for tc netem."""
import socket, threading, time, json
N=100

def run_udp():
    rx=socket.socket(socket.AF_INET,socket.SOCK_DGRAM); rx.bind(("127.0.0.1",0)); rx.settimeout(2)
    addr=rx.getsockname(); received=[]; done=threading.Event()
    def listen():
        while len(received)<N:
            try: data,_=rx.recvfrom(2048); received.append((int(data.split(b":",1)[0]),time.perf_counter()))
            except socket.timeout: break
        done.set()
    t=threading.Thread(target=listen); t.start(); sent=[]
    for i in range(N):
        stamp=time.perf_counter(); sent.append(stamp); rx.sendto(f"{i}:{stamp}".encode(),addr)
    done.wait(3); rx.close(); t.join()
    order=[n for n,_ in received]
    return {"sent":N,"received":len(order),"in_order":order==sorted(order),"missing":N-len(order)}

def run_tcp():
    server=socket.socket(); server.bind(("127.0.0.1",0)); server.listen(); addr=server.getsockname(); got=[]
    def accept():
        c,_=server.accept(); buf=b""
        while len(got)<N:
            x=c.recv(4096)
            if not x: break
            buf+=x
            while b"\n" in buf:
                line,buf=buf.split(b"\n",1); got.append(int(json.loads(line)["n"]))
        c.close()
    t=threading.Thread(target=accept); t.start(); c=socket.create_connection(addr)
    for i in range(N): c.sendall((json.dumps({"n":i})+"\n").encode())
    c.shutdown(socket.SHUT_WR); t.join(3); c.close(); server.close()
    return {"sent":N,"received":len(got),"in_order":got==list(range(N)),"missing":N-len(got)}

if __name__=="__main__": print(json.dumps({"tcp_localhost":run_tcp(),"udp_localhost":run_udp(),"note":"No artificial loss is applied. Repeat under an authorized Linux tc netem profile for network-loss measurements."},indent=2))
