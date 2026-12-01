"""Playful two-screen Windows client for the TCP group chat."""
import base64, ctypes, json, os, queue, socket, subprocess, sys, tempfile, threading, tkinter as tk
from tkinter import ttk, messagebox, simpledialog

INK="#f5f2ff"; MUTED="#aaa4bb"; PURPLE="#a78bfa"; PINK="#fb7185"; BG="#111018"; PANEL="#1d1a28"
WALLPAPERS=[("#15121d","#211725"),("#101922","#17152a"),("#211711","#27151c"),("#10201b","#171c28")]
EMOJIS=["😀","😂","🥰","😍","😎","😭","😅","🤔","🙌","👏","❤️","💜","✨","🎉","🔥","🌸","👋","👍"]

class ChatApp:
    def __init__(self,root):
        self.root=root; root.title("Bloom Chat"); root.geometry("900x700"); root.minsize(680,560)
        self.events=queue.Queue(); self.outgoing=queue.Queue(); self.sock=None; self.connected=False; self.username=""; self.wallpaper=0; self.voice_file=None
        self.recording=False
        self.style=ttk.Style(); self.style.theme_use("clam")
        self.style.configure("TFrame",background=BG); self.style.configure("TLabel",background=BG,foreground=INK,font=("Segoe UI",10))
        self.style.configure("Title.TLabel",font=("Segoe UI Semibold",26),foreground=INK)
        self.style.configure("Accent.TButton",font=("Segoe UI Semibold",10),padding=(15,10),background=PURPLE,foreground="white")
        self.style.map("Accent.TButton",background=[("active","#6143d2")])
        self.show_connect(); root.protocol("WM_DELETE_WINDOW",self.close); root.after(100,self.poll)

    def clear(self):
        for w in self.root.winfo_children(): w.destroy()

    def show_connect(self):
        self.clear(); self.root.configure(bg=BG)
        page=ttk.Frame(self.root,padding=44); page.pack(fill="both",expand=True)
        ttk.Label(page,text="✿  BLOOM CHAT",style="Title.TLabel").pack(anchor="w",pady=(24,4))
        ttk.Label(page,text="A little room for good conversations",foreground=MUTED,font=("Segoe UI",12)).pack(anchor="w",pady=(0,30))
        card=tk.Frame(page,bg=PANEL,padx=30,pady=26,highlightthickness=1,highlightbackground="#393247")
        card.pack(fill="x",anchor="n")
        tk.Label(card,text="Come on in",bg=PANEL,fg=INK,font=("Segoe UI Semibold",18)).grid(row=0,column=0,columnspan=2,sticky="w",pady=(0,18))
        for i,(label,value) in enumerate((("Server address","127.0.0.1"),("Port","5000"),("Your nickname",""))):
            tk.Label(card,text=label,bg=PANEL,fg=MUTED,font=("Segoe UI",10)).grid(row=1,column=i,sticky="w",padx=(0,12),pady=(0,7))
        self.host=tk.Entry(card,font=("Segoe UI",12),relief="flat",bg="#292536",fg=INK,insertbackground=INK); self.host.insert(0,"127.0.0.1"); self.host.grid(row=2,column=0,sticky="ew",padx=(0,12),ipady=8)
        self.port=tk.Entry(card,width=8,font=("Segoe UI",12),relief="flat",bg="#292536",fg=INK,insertbackground=INK); self.port.insert(0,"5000"); self.port.grid(row=2,column=1,sticky="ew",padx=(0,12),ipady=8)
        self.name=tk.Entry(card,font=("Segoe UI",12),relief="flat",bg="#292536",fg=INK,insertbackground=INK); self.name.grid(row=2,column=2,sticky="ew",padx=(0,12),ipady=8)
        self.connect_btn=ttk.Button(card,text="Join chat  →",style="Accent.TButton",command=self.connect); self.connect_btn.grid(row=3,column=0,columnspan=3,sticky="ew",pady=(18,0))
        card.columnconfigure(0,weight=3); card.columnconfigure(1,weight=1); card.columnconfigure(2,weight=3)
        self.login_status=tk.Label(page,text="Use 127.0.0.1 when the server is on this computer.",bg=BG,fg=MUTED,font=("Segoe UI",10)); self.login_status.pack(anchor="w",pady=15)
        self.name.bind("<Return>",lambda e:self.connect())

    def connect(self):
        host=self.host.get().strip(); name=self.name.get().strip()
        try: port=int(self.port.get())
        except ValueError: self.login_status.configure(text="Enter a valid port number.",fg="#c04768"); return
        if not host or not name or not 1<=port<=65535: self.login_status.configure(text="Fill in the server, port and nickname.",fg="#c04768"); return
        self.username=name; self.outgoing=queue.Queue(); self.connect_btn.configure(state="disabled",text="Connecting…")
        threading.Thread(target=self.network,args=(host,port,name,self.outgoing),daemon=True).start()

    def network(self,host,port,name,outgoing):
        try:
            s=socket.create_connection((host,port),timeout=5); s.settimeout(None); s.sendall((json.dumps({"type":"join","username":name})+"\n").encode()); self.sock=s
            threading.Thread(target=self.reader,args=(s,outgoing),daemon=True).start(); threading.Thread(target=self.writer,args=(s,outgoing),daemon=True).start()
        except OSError as e: self.events.put(("connect_error",str(e)))

    def reader(self,s,outgoing):
        buf=b""
        try:
            while True:
                chunk=s.recv(4096)
                if not chunk: break
                buf+=chunk
                while b"\n" in buf:
                    line,buf=buf.split(b"\n",1); self.events.put(("message",json.loads(line.decode())))
                if len(buf)>1_100_000: raise ValueError("Incoming message is too large")
        except (OSError,ValueError,json.JSONDecodeError,UnicodeDecodeError) as e: self.events.put(("network_error",str(e)))
        finally: outgoing.put(None); self.events.put(("disconnected",None))

    def writer(self,s,outgoing):
        while True:
            data=outgoing.get()
            if data is None:return
            try:s.sendall(data)
            except OSError as e:self.events.put(("network_error",str(e)));return

    def enqueue(self,obj):
        if self.connected:self.outgoing.put((json.dumps(obj,ensure_ascii=True)+"\n").encode())

    def show_chat(self):
        self.connected=True; self.clear(); self.root.configure(bg=BG)
        shell=ttk.Frame(self.root,padding=(22,18)); shell.pack(fill="both",expand=True)
        top=tk.Frame(shell,bg=BG); top.pack(fill="x",pady=(0,14))
        tk.Label(top,text="✿",bg=BG,fg=PURPLE,font=("Segoe UI",24)).pack(side="left")
        title=tk.Frame(top,bg=BG); title.pack(side="left",padx=9)
        tk.Label(title,text="Bloom Chat",bg=BG,fg=INK,font=("Segoe UI Semibold",17)).pack(anchor="w")
        tk.Label(title,text="Room conversation  ·  You are "+self.username,bg=BG,fg=MUTED,font=("Segoe UI",9)).pack(anchor="w")
        ttk.Button(top,text="New chat window",command=self.new_window).pack(side="right",padx=(8,0))
        ttk.Button(top,text="Change wallpaper",command=self.change_wallpaper).pack(side="right")
        bar=tk.Frame(shell,bg=PANEL,padx=10,pady=9,highlightthickness=1,highlightbackground="#393247"); bar.pack(fill="x",side="bottom",pady=(13,0))
        tools=tk.Frame(bar,bg=PANEL); tools.pack(fill="x",pady=(0,6))
        for label,command in (("☺ Emoji",self.open_emoji),("✦ Make a sticker",self.make_sticker)):
            tk.Button(tools,text=label,command=command,bg=PANEL,fg=PURPLE,relief="flat",font=("Segoe UI Semibold",9),cursor="hand2").pack(side="left",padx=(0,12))
        self.voice_btn=tk.Button(tools,text="🎙 Voice note",command=self.voice_note,bg=PANEL,fg=PURPLE,relief="flat",font=("Segoe UI Semibold",9),cursor="hand2");self.voice_btn.pack(side="left")
        row=tk.Frame(bar,bg=PANEL); row.pack(fill="x")
        self.input=tk.Text(row,height=2,wrap="word",font=("Segoe UI",11),bd=0,bg="#292536",fg=INK,insertbackground=INK)
        self.input.pack(side="left",fill="x",expand=True,padx=(4,10)); self.input.insert("1.0","Write something lovely…"); self.input.configure(fg="#aaa5b7")
        self.input.bind("<FocusIn>",self.clear_hint); self.input.bind("<Return>",self.send_from_enter)
        self.send_btn=ttk.Button(row,text="Send  ➤",style="Accent.TButton",command=self.send); self.send_btn.pack(side="right")
        self.feed=tk.Text(shell,state="disabled",wrap="word",bd=0,padx=18,pady=15,font=("Segoe UI",11),spacing1=4,spacing3=8)
        self.feed.pack(fill="both",expand=True)
        self.feed.tag_configure("mine",justify="right",foreground="#fff",background="#7255d8",lmargin1=100,lmargin2=100,rmargin=8,spacing1=8,spacing3=8)
        self.feed.tag_configure("other",justify="left",foreground=INK,background="#292536",lmargin1=8,lmargin2=8,rmargin=100,spacing1=8,spacing3=8)
        self.feed.tag_configure("sys",justify="center",foreground=MUTED,font=("Segoe UI",9,"italic"),spacing1=6,spacing3=6)
        self.apply_wallpaper(); self.add_system(self.username+" joined the room")

    def clear_hint(self,event=None):
        if self.input.get("1.0","end-1c")=="Write something lovely…":self.input.delete("1.0","end");self.input.configure(fg=INK)

    def send_from_enter(self,event):self.send();return "break"
    def send(self):
        text=self.input.get("1.0","end-1c").strip()
        if text and text!="Write something lovely…":self.enqueue({"type":"chat","text":text});self.input.delete("1.0","end")
        self.input.focus_set()

    def add_system(self,text):
        self.feed.configure(state="normal");self.feed.insert("end",text+"\n","sys");self.feed.see("end");self.feed.configure(state="disabled")
    def add_message(self,sender,text,kind="chat"):
        self.feed.configure(state="normal")
        mine=sender==self.username; tag="mine" if mine else "other"
        prefix="You" if mine else sender
        if kind=="sticker": text="✦  "+text+"  ✦"
        if kind=="voice": text="🎙 Voice note  ·  "+text
        self.feed.insert("end",f"{prefix}\n{text}\n\n",tag); self.feed.see("end");self.feed.configure(state="disabled")

    def apply_wallpaper(self):
        bg,_=WALLPAPERS[self.wallpaper];self.feed.configure(bg=bg)
    def change_wallpaper(self):self.wallpaper=(self.wallpaper+1)%len(WALLPAPERS);self.apply_wallpaper()

    def open_emoji(self):
        w=tk.Toplevel(self.root);w.title("Pick an emoji");w.resizable(False,False);w.configure(bg=PANEL)
        for i,e in enumerate(EMOJIS):tk.Button(w,text=e,font=("Segoe UI Emoji",18),bg=PANEL,fg=INK,relief="flat",command=lambda x=e:(self.clear_hint(),self.input.insert("insert",x),w.destroy())).grid(row=i//6,column=i%6,padx=5,pady=5)

    def make_sticker(self):
        text=simpledialog.askstring("Make a sticker","What should your sticker say?",parent=self.root)
        if text and text.strip():self.enqueue({"type":"sticker","text":text[:80]})

    def voice_note(self):
        if os.name!="nt": return
        try:
            mci=ctypes.windll.winmm.mciSendStringW
            if not self.recording:
                if mci('open new type waveaudio alias bloomrec',None,0,0): raise RuntimeError("Windows could not open the microphone.")
                mci('record bloomrec',None,0,0);self.recording=True;self.mci=mci;self.voice_btn.configure(text="■ Stop and send")
                self.root.after(20000,self.finish_voice)
            else:self.finish_voice()
        except Exception as exc: messagebox.showerror("Voice note",str(exc),parent=self.root)

    def finish_voice(self):
        if not self.recording:return
        self.recording=False;self.voice_btn.configure(text="🎙 Voice note")
        path=os.path.join(tempfile.gettempdir(),"bloom_voice_"+str(os.getpid())+".wav")
        try:
            self.mci('stop bloomrec',None,0,0);err=self.mci(f'save bloomrec "{path}"',None,0,0);self.mci('close bloomrec',None,0,0)
            if err or not os.path.exists(path):raise RuntimeError("No recording was created. Check microphone access.")
            with open(path,"rb") as f: audio=base64.b64encode(f.read()).decode("ascii")
            self.enqueue({"type":"voice","audio":audio});self.add_system("Voice note sent")
        except Exception as exc: messagebox.showerror("Voice note",str(exc),parent=self.root)

    def poll(self):
        try:
            while True:
                kind,val=self.events.get_nowait()
                if kind=="connect_error":
                    self.connect_btn.configure(state="normal",text="Join chat →");self.login_status.configure(text="Could not connect: "+val,fg="#c04768")
                elif kind=="message":
                    m=val;typ=m.get("type")
                    if typ=="joined": self.show_chat()
                    elif typ=="message": self.add_message(m.get("username","?"),m.get("text",""))
                    elif typ=="sticker":self.add_message(m.get("username","?"),m.get("text",""),"sticker")
                    elif typ=="voice":self.receive_voice(m.get("username","?"),m.get("audio",""))
                    elif typ=="system":self.add_system(m.get("text",""))
                    elif typ=="error":self.add_system("Server: "+m.get("text",""))
                elif kind=="network_error":
                    if self.connected:self.add_system("Connection issue: "+val)
                elif kind=="disconnected":
                    if self.connected:self.add_system("Disconnected from server");self.connected=False
        except queue.Empty:pass
        self.root.after(100,self.poll)

    def new_window(self):subprocess.Popen([sys.executable,__file__])
    def receive_voice(self,sender,data):
        try:
            audio=base64.b64decode(data,validate=True);f=tempfile.NamedTemporaryFile(delete=False,suffix=".wav");f.write(audio);f.close()
            import winsound
            self.feed.configure(state="normal");self.feed.insert("end",sender+" sent a voice note  ","other")
            btn=tk.Button(self.feed,text="▶ Play",command=lambda p=f.name:winsound.PlaySound(p,winsound.SND_FILENAME|winsound.SND_ASYNC),bg=PANEL,fg=PURPLE,relief="flat");self.feed.window_create("end",window=btn);self.feed.insert("end","\n\n");self.feed.see("end");self.feed.configure(state="disabled")
        except Exception:self.add_system(sender+" sent a voice message")
    def close(self):
        self.connected=False
        try:self.outgoing.put(None)
        except Exception:pass
        if self.sock:
            try:self.sock.shutdown(socket.SHUT_RDWR);self.sock.close()
            except OSError:pass
        self.root.destroy()

if __name__=="__main__":
    root=tk.Tk();ChatApp(root);root.mainloop()
