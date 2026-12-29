import asyncio, json, urllib.request
import websockets

async def main():
    with urllib.request.urlopen('http://127.0.0.1:9223/json/list') as r:
        target = next(t for t in json.load(r) if t.get('type') == 'page')
    async with websockets.connect(target['webSocketDebuggerUrl'], max_size=32*1024*1024) as ws:
        await ws.send(json.dumps({'id':1,'method':'Runtime.evaluate','params':{'expression':'JSON.stringify({title:document.title,text:document.body.innerText,html:document.documentElement.outerHTML.slice(0,2000)})','returnByValue':True}}))
        while True:
            message=json.loads(await ws.recv())
            if message.get('id') == 1:
                print(message['result']['result'].get('value'))
                return

asyncio.run(main())
