"""Small terminal client for the newline-delimited JSON TCP chat."""
import json, os, socket, sys, threading

def main():
    host=os.getenv("CHAT_HOST","127.0.0.1"); port=int(os.getenv("CHAT_PORT","5000"))
    username=sys.argv[1] if len(sys.argv)>1 else input("Username: ").strip()
    s=socket.create_connection((host,port)); s.sendall((json.dumps({"type":"join","username":username})+"\n").encode())
    def receive():
        buf=b""
        try:
            while True:
                part=s.recv(4096)
                if not part: print("\n[disconnected]"); return
                buf+=part
                while b"\n" in buf:
                    line,buf=buf.split(b"\n",1)
                    try:
                        m=json.loads(line)
                        if m["type"]=="message": print(f"\n{m['username']}: {m['text']}")
                        else: print(f"\n[{m['type']}] {m.get('text',m.get('username',''))}")
                        print("> ",end="",flush=True)
                    except (ValueError,KeyError): print("\n[invalid server frame]")
        except OSError: pass
    threading.Thread(target=receive,daemon=True).start()
    try:
        while True:
            text=input("> ")
            if text=="/quit": break
            s.sendall((json.dumps({"type":"chat","text":text},ensure_ascii=True)+"\n").encode())
    except (EOFError,KeyboardInterrupt): pass
    finally: s.close()
if __name__=="__main__": main()
