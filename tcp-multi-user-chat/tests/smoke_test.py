"""Local integration checks for core framing and multi-client behavior."""
import json, os, socket, subprocess, sys, time
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
PY=sys.executable
PORT=15673

class Client:
    def __init__(self,name):
        self.s=socket.create_connection(("127.0.0.1",PORT),timeout=2); self.s.settimeout(2); self.buf=b""
        self.send({"type":"join","username":name}); assert self.read()["type"]=="joined"
    def send(self,obj): self.s.sendall((json.dumps(obj)+"\n").encode())
    def read(self):
        while b"\n" not in self.buf:
            b=self.s.recv(4096)
            if not b: raise AssertionError("unexpected EOF")
            self.buf+=b
        line,self.buf=self.buf.split(b"\n",1); return json.loads(line)
    def read_type(self,kind):
        while True:
            msg=self.read()
            if msg.get("type")==kind: return msg
    def close(self): self.s.close()

env=os.environ.copy(); env["CHAT_HOST"]="127.0.0.1"; env["CHAT_PORT"]=str(PORT)
p=subprocess.Popen([PY,str(ROOT/"server.py")],cwd=ROOT,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
clients=[]
try:
    for _ in range(40):
        try: probe=socket.create_connection(("127.0.0.1",PORT),timeout=.2); probe.close(); break
        except OSError: time.sleep(.1)
    else: raise AssertionError("server did not start")
    a=Client("alice"); b=Client("bob"); c=Client("carol"); clients=[a,b,c]
    # One frame fragmented over two sends; every peer gets it.
    frame=(json.dumps({"type":"chat","text":"split-frame"})+"\n").encode()
    a.s.sendall(frame[:7]); time.sleep(.03); a.s.sendall(frame[7:])
    assert all(x.read_type("message")["text"]=="split-frame" for x in clients)
    # Two frames coalesced in one send; each peer receives both intact.
    payload=b"".join((json.dumps({"type":"chat","text":v})+"\n").encode() for v in ("one","two"))
    b.s.sendall(payload)
    assert [[x.read_type("message")["text"],x.read_type("message")["text"]] for x in clients]==[["one","two"]]*3
    # Malformed JSON returns an error without taking down the server.
    c.s.sendall(b"{bad json}\n"); assert c.read()["type"]=="error"
    c.send({"type":"chat","text":"still-alive"}); assert all(x.read_type("message")["text"]=="still-alive" for x in clients)
    # Nickname is released on disconnect and can be reused.
    c.close(); clients.remove(c); time.sleep(.1)
    c2=Client("carol"); clients.append(c2); assert c2
    print("PASS: three clients, split/coalesced framing, malformed input recovery, disconnect/reconnect")
finally:
    for c in clients: c.close()
    p.terminate()
    try: p.wait(timeout=3)
    except subprocess.TimeoutExpired: p.kill(); p.wait()
