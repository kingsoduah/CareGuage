"""Screenshot live Streamlit pages through Chrome DevTools (waits for the websocket render).

usage: python tools/shoot.py <base_url> <out_dir> <width> page1 [page2 ...]   ('' or 'home' = root)
"""
import base64, json, subprocess, sys, time, urllib.request
from pathlib import Path

import websocket

CHROME = r"C:/Program Files/Google/Chrome/Application/chrome.exe"
base, out, width, pages = sys.argv[1], Path(sys.argv[2]), int(sys.argv[3]), sys.argv[4:]
out.mkdir(parents=True, exist_ok=True)
prof = Path(__file__).resolve().parents[1] / ".chrome-shot"
proc = subprocess.Popen([CHROME, "--headless=new", "--disable-gpu", "--remote-debugging-port=9333",
                         f"--user-data-dir={prof}", f"--window-size={width},1000", "--hide-scrollbars", "about:blank"])
try:
    for _ in range(120):
        try:
            tabs = json.load(urllib.request.urlopen("http://127.0.0.1:9333/json"))
            break
        except Exception:
            time.sleep(0.5)
    ws_url = [t for t in tabs if t["type"] == "page"][0]["webSocketDebuggerUrl"]
    ws = websocket.create_connection(ws_url, timeout=120)
    n = [0]

    def call(method, **params):
        n[0] += 1
        ws.send(json.dumps({"id": n[0], "method": method, "params": params}))
        while True:
            m = json.loads(ws.recv())
            if m.get("id") == n[0]:
                return m.get("result", {})

    call("Emulation.setDeviceMetricsOverride", width=width, height=1000, deviceScaleFactor=1, mobile=width < 600)
    for p in pages:
        name = p or "home"
        call("Page.navigate", url=f"{base}/{'' if p == 'home' else p}")
        time.sleep(30)
        h = call("Runtime.evaluate", expression="Math.max(...[...document.querySelectorAll('*')].map(e=>e.scrollHeight))",
                 returnByValue=True)["result"]["value"]
        h = min(int(h), 9000)
        call("Emulation.setDeviceMetricsOverride", width=width, height=h, deviceScaleFactor=1, mobile=width < 600)
        time.sleep(3)
        img = call("Page.captureScreenshot", format="png", captureBeyondViewport=True)["data"]
        (out / f"{name}_{width}.png").write_bytes(base64.b64decode(img))
        call("Emulation.setDeviceMetricsOverride", width=width, height=1000, deviceScaleFactor=1, mobile=width < 600)
        print("saved", name, h)
finally:
    proc.terminate()
