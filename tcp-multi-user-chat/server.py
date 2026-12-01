"""Threaded newline-delimited JSON TCP chat server."""
import json
import logging
import os
import socket
import threading
from dataclasses import dataclass

HOST = os.getenv("CHAT_HOST", "0.0.0.0")
PORT = int(os.getenv("CHAT_PORT", "5000"))
MAX_LINE = 1_100_000
USERNAME_RE = __import__("re").compile(r"^[A-Za-z0-9_-]{1,24}$")
logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"), format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("tcpchat")

@dataclass(eq=False)
class Peer:
    sock: socket.socket
    address: tuple
    username: str = ""
    buffer: bytes = b""
    send_lock: threading.Lock = __import__("dataclasses").field(default_factory=threading.Lock)

class ChatServer:
    def __init__(self, host=HOST, port=PORT):
        self.host, self.port = host, port
        self.lock = threading.RLock()
        self.peers = set()
        self.names = set()
        self.stopping = threading.Event()
        self.listener = None

    def send(self, peer, obj):
        data = (json.dumps(obj, ensure_ascii=True, separators=(",", ":")) + "\n").encode()
        with peer.send_lock:
            peer.sock.sendall(data)

    def broadcast(self, obj, exclude=None):
        with self.lock:
            peers = list(self.peers)
        for peer in peers:
            if peer is not exclude:
                try: self.send(peer, obj)
                except OSError: self.remove(peer, "send failure")

    def remove(self, peer, reason):
        with self.lock:
            if peer not in self.peers: return
            self.peers.remove(peer)
            if peer.username: self.names.discard(peer.username)
        try: peer.sock.shutdown(socket.SHUT_RDWR)
        except OSError: pass
        peer.sock.close()
        log.info("disconnect address=%s username=%s reason=%s", peer.address, peer.username, reason)
        if peer.username: self.broadcast({"type":"system","text":f"{peer.username} left"})

    def process(self, peer, message):
        try:
            obj = json.loads(message.decode("utf-8"))
            if not isinstance(obj, dict): raise ValueError("object required")
            if not peer.username:
                name = obj.get("type") == "join" and obj.get("username")
                if not isinstance(name, str) or not USERNAME_RE.fullmatch(name):
                    self.send(peer,{"type":"error","text":"First message must join with username (1-24 letters, digits, _ or -)."}); return False
                with self.lock:
                    if name in self.names:
                        self.send(peer,{"type":"error","text":"Username is already in use."}); return False
                    peer.username=name; self.names.add(name)
                log.info("join address=%s username=%s",peer.address,name)
                self.send(peer,{"type":"joined","username":name})
                self.broadcast({"type":"system","text":f"{name} joined"},exclude=peer)
                return True
            if obj.get("type") != "chat":
                if obj.get("type") == "sticker":
                    text = obj.get("text")
                    if not isinstance(text, str) or not text.strip() or len(text) > 80:
                        self.send(peer,{"type":"error","text":"Sticker text must contain 1-80 characters."}); return False
                    self.broadcast({"type":"sticker","username":peer.username,"text":text})
                    return True
                if obj.get("type") == "voice":
                    audio = obj.get("audio")
                    if not isinstance(audio, str) or len(audio) > 1_000_000:
                        self.send(peer,{"type":"error","text":"Voice note is missing or too large."}); return False
                    self.broadcast({"type":"voice","username":peer.username,"audio":audio})
                    return True
                self.send(peer,{"type":"error","text":"Only chat messages are accepted after joining."}); return False
            text=obj.get("text")
            if not isinstance(text,str) or not text.strip() or len(text)>2000:
                self.send(peer,{"type":"error","text":"Message must contain 1-2000 characters."}); return False
            self.broadcast({"type":"message","username":peer.username,"text":text})
            return True
        except (UnicodeDecodeError,json.JSONDecodeError,ValueError) as e:
            self.send(peer,{"type":"error","text":"Malformed JSON or UTF-8."}); log.warning("invalid input address=%s error=%s",peer.address,e); return False

    def handle(self, peer):
        reason="connection closed"
        try:
            while not self.stopping.is_set():
                chunk=peer.sock.recv(4096)
                if not chunk: break
                peer.buffer += chunk
                if len(peer.buffer)>MAX_LINE and b"\n" not in peer.buffer:
                    reason="oversized frame"; self.send(peer,{"type":"error","text":"Frame too large."}); break
                while b"\n" in peer.buffer:
                    line,peer.buffer=peer.buffer.split(b"\n",1)
                    if len(line)>MAX_LINE:
                        self.send(peer,{"type":"error","text":"Frame too large."}); reason="oversized frame"; return
                    if not self.process(peer,line):
                        # Recoverable validation errors do not kill the connection.
                        continue
        except (ConnectionResetError, BrokenPipeError, OSError) as e: reason=f"socket error: {e}"
        finally: self.remove(peer,reason)

    def serve_forever(self):
        self.listener=socket.socket(socket.AF_INET,socket.SOCK_STREAM)
        self.listener.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
        self.listener.bind((self.host,self.port)); self.listener.listen(64)
        self.listener.settimeout(1)
        log.info("listening host=%s port=%d",self.host,self.port)
        try:
            while not self.stopping.is_set():
                try: conn,addr=self.listener.accept()
                except socket.timeout: continue
                peer=Peer(conn,addr)
                with self.lock: self.peers.add(peer)
                threading.Thread(target=self.handle,args=(peer,),daemon=True).start()
        except KeyboardInterrupt: log.info("shutdown requested")
        finally:
            self.stopping.set()
            try: self.listener.close()
            except OSError: pass
            with self.lock: peers=list(self.peers)
            for peer in peers: self.remove(peer,"server shutdown")

if __name__ == "__main__": ChatServer().serve_forever()
