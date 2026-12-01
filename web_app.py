from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from pathlib import Path
import asyncio, json, logging
logging.basicConfig(level=logging.INFO)
log=logging.getLogger("bloomchat")
app=FastAPI(); peers={}; history=[]; lock=asyncio.Lock(); HISTORY_LIMIT=100
@app.get('/')
def home(): return FileResponse(Path(__file__).parent/'static'/'index.html')
@app.get('/health')
def health(): return {'ok':True}
@app.websocket('/ws')
async def ws_chat(ws:WebSocket):
    await ws.accept(); name=None
    try:
        while True:
            data=json.loads(await ws.receive_text())
            if name is None:
                candidate=data.get('username','').strip()
                if data.get('type')!='join' or not candidate or len(candidate)>24:
                    await ws.send_json({'type':'error','text':'Enter a nickname up to 24 characters.'});continue
                async with lock:
                    if candidate.casefold() in (n.casefold() for n in peers.values()):
                        await ws.send_json({'type':'error','text':'That nickname is already in use.'});continue
                    name=candidate;peers[ws]=name
                    previous=list(history)
                await ws.send_json({'type':'joined','username':name})
                await ws.send_json({'type':'history','items':previous})
                await broadcast({'type':'system','text':name+' joined'},ws);continue
            kind=data.get('type')
            if kind in ('call_offer','call_answer','call_ice','call_end'):
                target=data.get('to','').strip()
                if not target or len(target)>24:
                    await ws.send_json({'type':'error','text':'Enter the connected person’s nickname in “To nickname”.'});continue
                recipient=next((p for p,n in peers.items() if n.casefold()==target.casefold()),None)
                if not recipient:
                    await ws.send_json({'type':'error','text':'That person is not connected.'});continue
                signal={'type':kind,'from':name}
                if kind in ('call_offer','call_answer'):
                    sdp=data.get('sdp')
                    if not isinstance(sdp,dict) or sdp.get('type') not in ('offer','answer') or not isinstance(sdp.get('sdp'),str):
                        await ws.send_json({'type':'error','text':'Call setup data was invalid. Please try calling again.'});continue
                    signal['sdp']=sdp
                if kind=='call_ice':
                    candidate=data.get('candidate')
                    if not isinstance(candidate,dict):continue
                    signal['candidate']=candidate
                try:await recipient.send_json(signal)
                except Exception:
                    await ws.send_json({'type':'error','text':'Could not reach that person. Ask them to reconnect and try again.'});continue
                if kind=='call_offer':await ws.send_json({'type':'call_ringing','to':target})
                continue
            if kind not in ('chat','dm','sticker','voice'):continue
            # The browser listens for the canonical `message` event on chat frames.
            msg={'type':'message' if kind=='chat' else ('direct_message' if kind=='dm' else kind),'username':name}
            if kind=='voice':
                audio=data.get('audio','')
                if not isinstance(audio,str) or not audio or len(audio)>1_500_000:
                    await ws.send_json({'type':'error','text':'Voice note was empty or too large. Please record a shorter note.'});continue
                msg['audio']=audio
                msg['mime']=data.get('mime') if isinstance(data.get('mime'),str) else 'audio/webm'
            else:
                text=data.get('text','');limit=2000 if kind in ('chat','dm') else 80
                if not isinstance(text,str) or not text.strip() or len(text)>limit:continue
                msg['text']=text
                if kind in ('chat','dm') and isinstance(data.get('reply_to'),dict):
                    quote=data['reply_to']
                    if isinstance(quote.get('username'),str) and isinstance(quote.get('text'),str):
                        msg['reply_to']={'username':quote['username'][:24],'text':quote['text'][:120]}
            if kind in ('chat','dm') and isinstance(data.get('id'),str):msg['id']=data['id'][:80]
            if kind in ('chat','sticker'):
                history.append(msg.copy())
                if len(history)>HISTORY_LIMIT:del history[:-HISTORY_LIMIT]
            if kind=='chat':
                log.info("chat_received sender=%s chars=%d",name,len(msg['text']))
                delivered=await broadcast(msg)
                await ws.send_json({'type':'ack','id':msg.get('id'), 'recipients':max(0,delivered-1)})
                log.info("chat_broadcast sender=%s delivered=%d",name,delivered)
            elif kind=='dm':
                target=data.get('to','').strip()
                recipient=next((p for p,n in peers.items() if n.casefold()==target.casefold()),None)
                if not recipient:await ws.send_json({'type':'error','text':'That person is not connected.'});continue
                msg['to']=target
                await recipient.send_json(msg)
                await ws.send_json(msg)
                await ws.send_json({'type':'ack','id':msg.get('id'),'recipients':1})
            elif kind=='voice':
                delivered=await broadcast(msg)
                await ws.send_json({'type':'voice_ack','recipients':max(0,delivered-1)})
            else: await broadcast(msg)
    except (WebSocketDisconnect,ValueError):pass
    finally:
        async with lock:peers.pop(ws,None)
        if name:await broadcast({'type':'system','text':name+' left'})
async def broadcast(msg,exclude=None):
    async with lock: targets=[p for p in peers if p is not exclude]
    delivered=0
    for p in targets:
        try:await p.send_json(msg);delivered+=1
        except Exception:log.exception("broadcast_failed recipient=%s",peers.get(p,"unknown"))
    return delivered
