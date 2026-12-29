"""Record a captioned demo of the live Ocean Protection Gap application.

Uses Microsoft Edge's Chrome DevTools Protocol directly, so it needs only the
workspace Python environment and its existing ``websockets`` package.
"""

from __future__ import annotations

import argparse
import asyncio
import base64
import json
import time
import urllib.request
from pathlib import Path
from typing import Any

import websockets

APP_URL = "http://hk-core-participant-228395384.eu-west-3.elb.amazonaws.com/"


class CDPClient:
    def __init__(self, websocket_url: str) -> None:
        self.websocket_url = websocket_url
        self.websocket: Any = None
        self.receiver: asyncio.Task[None] | None = None
        self.pending: dict[int, asyncio.Future[dict[str, Any]]] = {}
        self.next_id = 0

    async def __aenter__(self) -> "CDPClient":
        self.websocket = await websockets.connect(
            self.websocket_url,
            max_size=32 * 1024 * 1024,
            open_timeout=15,
        )
        self.receiver = asyncio.create_task(self._receive())
        return self

    async def __aexit__(self, *_: object) -> None:
        if self.receiver:
            self.receiver.cancel()
        if self.websocket:
            await self.websocket.close()

    async def _receive(self) -> None:
        assert self.websocket is not None
        async for raw_message in self.websocket:
            message = json.loads(raw_message)
            message_id = message.get("id")
            if message_id in self.pending:
                future = self.pending.pop(message_id)
                if "error" in message:
                    future.set_exception(RuntimeError(str(message["error"])))
                else:
                    future.set_result(message.get("result", {}))

    async def send(self, method: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        assert self.websocket is not None
        self.next_id += 1
        message_id = self.next_id
        future: asyncio.Future[dict[str, Any]] = asyncio.get_running_loop().create_future()
        self.pending[message_id] = future
        await self.websocket.send(json.dumps({"id": message_id, "method": method, "params": params or {}}))
        return await asyncio.wait_for(future, timeout=30)

    async def evaluate(self, expression: str, await_promise: bool = False) -> Any:
        response = await self.send(
            "Runtime.evaluate",
            {
                "expression": expression,
                "awaitPromise": await_promise,
                "returnByValue": True,
                "userGesture": True,
            },
        )
        result = response.get("result", {})
        if result.get("subtype") == "error":
            raise RuntimeError(result.get("description", "Browser evaluation failed"))
        return result.get("value")


async def find_page_websocket(debug_port: int) -> str:
    url = f"http://127.0.0.1:{debug_port}/json/list"
    for _ in range(40):
        try:
            with urllib.request.urlopen(url, timeout=2) as response:
                targets = json.load(response)
            for target in targets:
                if target.get("type") == "page" and target.get("url") == "about:blank":
                    return str(target["webSocketDebuggerUrl"])
            for target in targets:
                if target.get("type") == "page" and not str(target.get("url", "")).startswith("chrome-extension://"):
                    return str(target["webSocketDebuggerUrl"])
        except Exception:
            pass
        await asyncio.sleep(0.5)
    raise RuntimeError(f"Could not connect to Edge on debugging port {debug_port}")


async def wait_for(client: CDPClient, condition: str, timeout: float, label: str) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            if await client.evaluate(f"Boolean({condition})"):
                return
        except Exception:
            pass
        await asyncio.sleep(0.3)
    raise TimeoutError(f"Timed out waiting for {label}")


async def inject_demo_ui(client: CDPClient) -> None:
    script = r"""
(() => {
  document.querySelectorAll('#kiro-demo-style,#kiro-demo-cursor,#kiro-demo-caption,#kiro-demo-title').forEach(el => el.remove());
  const style = document.createElement('style');
  style.id = 'kiro-demo-style';
  style.textContent = `
    #kiro-demo-cursor { position:fixed; z-index:2147483647; width:22px; height:22px;
      left:50%; top:50%; border:3px solid #fff; border-radius:50%; background:#00a88f;
      box-shadow:0 2px 10px rgba(0,0,0,.45),0 0 0 5px rgba(0,168,143,.25);
      transform:translate(-50%,-50%); opacity:0; transition:left .75s ease,top .75s ease,transform .16s ease,opacity .25s ease;
      pointer-events:none; }
    #kiro-demo-caption { position:fixed; z-index:2147483645; left:50%; bottom:24px;
      transform:translateX(-50%); max-width:980px; min-width:540px; box-sizing:border-box;
      padding:15px 24px 16px; border-radius:14px; color:#fff; background:rgba(8,38,54,.92);
      border:1px solid rgba(255,255,255,.22); box-shadow:0 8px 30px rgba(0,0,0,.28);
      font:600 25px/1.25 system-ui,-apple-system,'Segoe UI',sans-serif; text-align:center;
      opacity:0; transition:opacity .35s ease; pointer-events:none; }
    #kiro-demo-caption.show { opacity:1; }
    #kiro-demo-caption small { display:block; margin-bottom:5px; color:#64e0cd;
      font-size:13px; letter-spacing:.16em; text-transform:uppercase; }
    #kiro-demo-title { position:fixed; z-index:2147483646; inset:0; display:flex; align-items:center;
      justify-content:center; flex-direction:column; text-align:center; color:#fff;
      background:radial-gradient(circle at 78% 20%,rgba(32,186,166,.72),transparent 34%),
                 linear-gradient(135deg,#062b3d 0%,#07566a 55%,#098f83 100%);
      transition:opacity .75s ease; pointer-events:none; }
    #kiro-demo-title.hide { opacity:0; }
    #kiro-demo-title .mark { width:88px;height:88px;border-radius:50%;display:grid;place-items:center;
      margin-bottom:25px;background:#fff;color:#087565;font:800 42px system-ui;box-shadow:0 14px 40px rgba(0,0,0,.25); }
    #kiro-demo-title h1 { margin:0;max-width:1050px;font:750 54px/1.08 system-ui,-apple-system,'Segoe UI',sans-serif; }
    #kiro-demo-title p { margin:20px 0 0;font:400 25px/1.35 system-ui;color:#d9fffa; }
    .kiro-demo-focus { outline:4px solid #00a88f !important; outline-offset:5px !important;
      box-shadow:0 0 0 10px rgba(0,168,143,.18) !important; }
  `;
  document.head.appendChild(style);
  const cursor = document.createElement('div'); cursor.id = 'kiro-demo-cursor'; document.body.appendChild(cursor);
  const caption = document.createElement('div'); caption.id = 'kiro-demo-caption'; document.body.appendChild(caption);
  const title = document.createElement('div'); title.id = 'kiro-demo-title';
  title.innerHTML = `<div class="mark">O</div><h1>Ocean Protection Gap Intelligence</h1><p>From marine evidence to actionable insight</p>`;
  document.body.appendChild(title);
})();
"""
    await client.evaluate(script)


async def set_caption(client: CDPClient, text: str, kicker: str = "LIVE DEMO") -> None:
    await client.evaluate(
        "(() => { const el=document.querySelector('#kiro-demo-caption');"
        f"el.innerHTML='<small>'+{json.dumps(kicker)}+'</small>'+{json.dumps(text)};"
        "el.classList.add('show'); })()"
    )


async def hide_caption(client: CDPClient) -> None:
    await client.evaluate("document.querySelector('#kiro-demo-caption')?.classList.remove('show')")


async def move_to(client: CDPClient, element_expression: str, click: bool = False) -> None:
    script = f"""
(() => {{
  const el = {element_expression};
  if (!el) return null;
  el.scrollIntoView({{behavior:'smooth',block:'center',inline:'center'}});
  const r = el.getBoundingClientRect();
  return {{x:r.left+r.width/2,y:r.top+r.height/2}};
}})()
"""
    point = await client.evaluate(script)
    if not point:
        raise RuntimeError(f"Could not find demo element: {element_expression}")
    await asyncio.sleep(0.8)
    await client.evaluate(
        "(() => { const c=document.querySelector('#kiro-demo-cursor');"
        f"c.style.left={float(point['x'])!r}+'px';c.style.top={float(point['y'])!r}+'px'; }})()"
    )
    await asyncio.sleep(0.85)
    if click:
        await client.evaluate(
            f"(() => {{ const el={element_expression}; if(el){{el.focus();el.click();}} }})()"
        )
        await client.evaluate(
            "(() => {const c=document.querySelector('#kiro-demo-cursor');"
            "c.style.transform='translate(-50%,-50%) scale(.72)';"
            "setTimeout(()=>c.style.transform='translate(-50%,-50%) scale(1)',180);})()"
        )
        await asyncio.sleep(0.5)


async def focus_element(client: CDPClient, selector: str, duration: float = 5.0) -> None:
    await client.evaluate(
        f"document.querySelectorAll('.kiro-demo-focus').forEach(e=>e.classList.remove('kiro-demo-focus'));"
        f"document.querySelector({json.dumps(selector)})?.classList.add('kiro-demo-focus')"
    )
    await asyncio.sleep(duration)
    await client.evaluate(
        "document.querySelectorAll('.kiro-demo-focus').forEach(e=>e.classList.remove('kiro-demo-focus'))"
    )


async def type_text(client: CDPClient, selector: str, text: str) -> None:
    await client.evaluate(
        f"(() => {{ const el=document.querySelector({json.dumps(selector)}); el.focus(); el.value='';"
        "el.dispatchEvent(new Event('input',{bubbles:true})); })()"
    )
    for character in text:
        await client.evaluate(
            f"(() => {{ const el=document.querySelector({json.dumps(selector)});"
            f"el.value += {json.dumps(character)};"
            "el.dispatchEvent(new Event('input',{bubbles:true})); })()"
        )
        await asyncio.sleep(0.11)


async def capture_frames(client: CDPClient, frames_dir: Path, stop: asyncio.Event, fps: int) -> int:
    frame = 0
    interval = 1.0 / fps
    next_capture = time.monotonic()
    while not stop.is_set():
        response = await client.send(
            "Page.captureScreenshot",
            {"format": "jpeg", "quality": 82, "fromSurface": True, "captureBeyondViewport": False},
        )
        (frames_dir / f"frame_{frame:05d}.jpg").write_bytes(base64.b64decode(response["data"]))
        frame += 1
        next_capture += interval
        await asyncio.sleep(max(0.0, next_capture - time.monotonic()))
    return frame


async def click_example(client: CDPClient, label: str) -> None:
    expression = (
        "[...document.querySelectorAll('.agents-example')].find(el=>"
        f"el.textContent.includes({json.dumps(label)}))"
    )
    await move_to(client, expression, click=True)


async def run_demo(client: CDPClient, frames_dir: Path, fps: int, app_url: str) -> int:
    await client.send("Page.enable")
    await client.send("Runtime.enable")
    await client.send(
        "Emulation.setDeviceMetricsOverride",
        {"width": 1600, "height": 900, "deviceScaleFactor": 1, "mobile": False},
    )
    await client.send("Page.navigate", {"url": app_url})
    await wait_for(client, "document.readyState === 'complete'", 30, "page load")
    await wait_for(
        client,
        "document.querySelector('#country-search-input') && !document.querySelector('#country-search-input').disabled",
        45,
        "country search",
    )
    await asyncio.sleep(3)
    await inject_demo_ui(client)

    stop = asyncio.Event()
    capture_task = asyncio.create_task(capture_frames(client, frames_dir, stop, fps))
    recording_started = time.monotonic()
    try:
        await asyncio.sleep(4.5)
        await client.evaluate("document.querySelector('#kiro-demo-title').classList.add('hide')")
        await asyncio.sleep(1.5)
        await client.evaluate("document.querySelector('#kiro-demo-title').remove(); document.querySelector('#kiro-demo-cursor').style.opacity='1'")

        await set_caption(client, "Search any coastal nation and bring its marine evidence into focus.")
        await asyncio.sleep(2.5)
        await move_to(client, "document.querySelector('#country-search-input')", click=True)
        await type_text(client, "#country-search-input", "Fiji")
        await asyncio.sleep(0.7)
        await client.send("Input.dispatchKeyEvent", {"type": "keyDown", "key": "Enter", "code": "Enter", "windowsVirtualKeyCode": 13})
        await client.send("Input.dispatchKeyEvent", {"type": "keyUp", "key": "Enter", "code": "Enter", "windowsVirtualKeyCode": 13})
        await set_caption(client, "Fiji's land and Exclusive Economic Zone are selected automatically.")
        await wait_for(
            client,
            "document.querySelector('#country-panel h2')?.textContent.includes('Fiji')",
            30,
            "Fiji evidence card",
        )
        await asyncio.sleep(2)
        await set_caption(client, "The evidence card quantifies protection, important areas, pressure, and source datasets.")
        await focus_element(client, "#country-panel", 6)

        await set_caption(client, "Ocean Intelligence turns natural-language questions into grounded analysis.")
        await move_to(client, "document.querySelector('#tab-ask')", click=True)
        await asyncio.sleep(2)
        await click_example(client, "How protected is Fiji?")
        await set_caption(client, "Ask a prepared question or write your own.")
        await asyncio.sleep(1.5)
        await wait_for(
            client,
            "document.querySelector('.chat-send') && !document.querySelector('.chat-send').disabled && document.querySelector('#agents-log')?.textContent.length > 40",
            55,
            "Fiji assistant response",
        )
        await set_caption(client, "The answer stays tied to the country statistics shown on the map.")
        await focus_element(client, "#agents-log", 7)

        await set_caption(client, "The assistant can also update the map to reveal protection gaps.")
        await click_example(client, "Show gaps for KBAs")
        await asyncio.sleep(1.5)
        await wait_for(
            client,
            "document.querySelector('.chat-send') && !document.querySelector('.chat-send').disabled",
            45,
            "KBA gap response",
        )
        await set_caption(client, "KBA gap mode highlights important areas with no protection found in the source data.")
        await asyncio.sleep(7)

        elapsed = time.monotonic() - recording_started
        if elapsed < 58:
            await asyncio.sleep(58 - elapsed)
        await hide_caption(client)
        await client.evaluate(
            "(() => { document.querySelector('#kiro-demo-cursor').style.opacity='0'; const title=document.createElement('div');title.id='kiro-demo-title';"
            "title.innerHTML='<div class=\"mark\">O</div><h1>Evidence. Insight. Action.</h1>' +"
            "'<p>Ocean Protection Gap Intelligence</p>';document.body.appendChild(title); })()"
        )
        await asyncio.sleep(5)
    finally:
        stop.set()
    return await capture_task


async def main_async(args: argparse.Namespace) -> None:
    output_dir = Path(args.output_dir).resolve()
    frames_dir = output_dir / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)
    for old_frame in frames_dir.glob("frame_*.jpg"):
        old_frame.unlink()

    websocket_url = await find_page_websocket(args.debug_port)
    async with CDPClient(websocket_url) as client:
        frame_count = await run_demo(client, frames_dir, args.fps, args.app_url)
    print(json.dumps({"frames": frame_count, "fps": args.fps, "frames_dir": str(frames_dir)}))


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--debug-port", type=int, default=9222)
    parser.add_argument("--app-url", default=APP_URL)
    parser.add_argument("--fps", type=int, default=6)
    parser.add_argument("--output-dir", default=str(Path(__file__).parent))
    return parser.parse_args()


if __name__ == "__main__":
    asyncio.run(main_async(parse_args()))
