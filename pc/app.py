"""Chromecast Remote: a small local web app to find and control Chromecasts.

Run:  python app.py            (opens http://localhost:8765 in your browser)
      python app.py --lan      (also reachable from your phone on the same Wi-Fi)
      python app.py --host 192.168.1.50   (add a Chromecast by IP if it isn't found)
"""
import argparse
import json
import mimetypes
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

import pychromecast

PORT = 8765
casts = {}            # uuid -> Chromecast
casts_lock = threading.Lock()
known_hosts = []
browser = None        # CastBrowser from the last scan


def scan(timeout=6):
    """Discover Chromecasts on the network (mDNS plus any known IPs)."""
    global browser
    found, new_browser = pychromecast.get_chromecasts(
        timeout=timeout, known_hosts=known_hosts or None
    )
    if browser is not None:
        try:
            browser.stop_discovery()
        except Exception:
            pass
    browser = new_browser
    with casts_lock:
        for cc in found:
            key = str(cc.uuid)
            if key in casts:
                continue
            try:
                cc.wait(timeout=10)
            except Exception as exc:
                print(f"Could not connect to {cc.cast_info.friendly_name}: {exc}")
                continue
            casts[key] = cc
            print(f"Found: {cc.cast_info.friendly_name} ({cc.cast_info.model_name}) at {cc.cast_info.host}")
    return list_devices()


def device_info(key, cc):
    st = cc.status
    mc = cc.media_controller.status
    return {
        "id": key,
        "name": cc.cast_info.friendly_name,
        "model": cc.cast_info.model_name,
        "host": cc.cast_info.host,
        "app": st.display_name if st else None,
        "volume": round(st.volume_level, 2) if st else None,
        "muted": st.volume_muted if st else None,
        "player_state": mc.player_state if mc else None,
        "title": mc.title if mc else None,
        "current_time": mc.adjusted_current_time if mc else None,
        "duration": mc.duration if mc else None,
    }


def list_devices():
    with casts_lock:
        return [device_info(k, cc) for k, cc in casts.items()]


def guess_type(url):
    path = urlparse(url).path.lower()
    if path.endswith(".m3u8"):
        return "application/x-mpegURL"
    if path.endswith(".mpd"):
        return "application/dash+xml"
    t, _ = mimetypes.guess_type(path)
    return t or "video/mp4"


def control(key, action, body):
    with casts_lock:
        cc = casts.get(key)
    if cc is None:
        raise ValueError("Unknown device. Try scanning again.")
    mc = cc.media_controller
    if action == "play":
        mc.play()
    elif action == "pause":
        mc.pause()
    elif action == "stop":
        mc.stop()
    elif action == "quit":
        cc.quit_app()
    elif action == "volume":
        cc.set_volume(max(0.0, min(1.0, float(body["level"]))))
    elif action == "mute":
        cc.set_volume_muted(bool(body.get("muted", True)))
    elif action == "seek":
        mc.seek(float(body["seconds"]))
    elif action == "cast":
        url = body["url"].strip()
        ctype = (body.get("content_type") or "").strip() or guess_type(url)
        mc.play_media(url, ctype, title=body.get("title") or None,
                      stream_type="BUFFERED")
        mc.block_until_active(timeout=15)
    else:
        raise ValueError(f"Unknown action: {action}")
    time.sleep(0.4)  # give the device a moment to report its new state
    return device_info(key, cc)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send_json(self, data, code=200):
        raw = json.dumps(data).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def request_is_safe(self):
        """Block other websites from driving the remote (CSRF / DNS rebinding)."""
        host = (self.headers.get("Host") or "").rsplit(":", 1)[0].strip("[]")
        if host != "localhost" and not all(c.isdigit() or c in ".:" for c in host):
            return False
        origin = self.headers.get("Origin")
        if origin and urlparse(origin).netloc != self.headers.get("Host"):
            return False
        return True

    def do_GET(self):
        if not self.request_is_safe():
            self.send_json({"error": "forbidden"}, 403)
            return
        if self.path in ("/", "/index.html"):
            raw = PAGE.encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
        elif self.path == "/api/devices":
            self.send_json(list_devices())
        else:
            self.send_json({"error": "not found"}, 404)

    def do_POST(self):
        ctype = (self.headers.get("Content-Type") or "").split(";")[0].strip()
        if not self.request_is_safe() or ctype != "application/json":
            self.send_json({"error": "forbidden"}, 403)
            return
        length = int(self.headers.get("Content-Length") or 0)
        try:
            body = json.loads(self.rfile.read(length) or b"{}")
        except json.JSONDecodeError:
            body = {}
        parts = self.path.strip("/").split("/")
        try:
            if parts == ["api", "scan"]:
                self.send_json(scan())
            elif parts == ["api", "add_host"]:
                host = body["host"].strip()
                if host and host not in known_hosts:
                    known_hosts.append(host)
                self.send_json(scan())
            elif len(parts) == 4 and parts[0] == "api" and parts[1] == "device":
                self.send_json(control(parts[2], parts[3], body))
            else:
                self.send_json({"error": "not found"}, 404)
        except Exception as exc:
            self.send_json({"error": str(exc)}, 400)


PAGE = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Chromecast Remote</title>
<style>
 :root{color-scheme:light dark;--bg:#f4f5f7;--card:#fff;--fg:#1d1f23;--mut:#6b7078;--acc:#2f6fed;--line:#e1e3e8}
 @media (prefers-color-scheme:dark){:root{--bg:#15171a;--card:#1f2226;--fg:#eceef1;--mut:#9aa0a8;--acc:#6b9bff;--line:#30343a}}
 *{box-sizing:border-box}body{margin:0;font:15px/1.4 system-ui,sans-serif;background:var(--bg);color:var(--fg)}
 main{max-width:640px;margin:0 auto;padding:20px}
 h1{font-size:20px;margin:0 0 4px}.sub{color:var(--mut);margin:0 0 16px}
 .row{display:flex;gap:8px;flex-wrap:wrap;align-items:center}
 button{font:inherit;border:1px solid var(--line);background:var(--card);color:var(--fg);border-radius:8px;padding:8px 14px;cursor:pointer}
 button.pri{background:var(--acc);border-color:var(--acc);color:#fff}button:disabled{opacity:.5;cursor:wait}
 input{font:inherit;padding:8px 10px;border-radius:8px;border:1px solid var(--line);background:var(--card);color:var(--fg);flex:1;min-width:0}
 .card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:16px;margin-top:14px}
 .name{font-weight:600;font-size:17px}.meta{color:var(--mut);font-size:13px}
 .now{margin:10px 0;padding:8px 10px;border-radius:8px;background:var(--bg)}
 input[type=range]{padding:0;flex:1}
 #msg{min-height:20px;color:var(--mut);margin-top:10px}#msg.err{color:#d33}
 details{margin-top:12px}summary{cursor:pointer;color:var(--mut)}
</style></head><body><main>
<h1>Chromecast Remote</h1>
<p class="sub">Finds Chromecasts on your network. No Google Home needed.</p>
<div class="row"><button class="pri" id="scan">Scan for devices</button></div>
<details><summary>Not found? Add by IP address</summary>
 <div class="row" style="margin-top:8px"><input id="ip" placeholder="e.g. 192.168.1.50"><button id="addip">Add</button></div>
 <p class="meta">Find the IP in your router's list of connected devices.</p>
</details>
<div id="msg"></div>
<div id="list"></div>
</main>
<script>
const $=s=>document.querySelector(s);
const msg=(t,err)=>{const m=$('#msg');m.textContent=t||'';m.className=err?'err':''};
async function api(path,body){
  const r=await fetch(path,{method:body===undefined?'GET':'POST',headers:{'Content-Type':'application/json'},body:body===undefined?undefined:JSON.stringify(body)});
  const d=await r.json(); if(!r.ok) throw new Error(d.error||r.statusText); return d;
}
const fmt=s=>{if(s==null)return'';s=Math.floor(s);return Math.floor(s/60)+':'+String(s%60).padStart(2,'0')};
const esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
let dragging=false;
function render(list){
  const el=$('#list');
  if(!list.length){el.innerHTML='<div class="card meta">No devices yet. Press Scan.</div>';return}
  el.innerHTML=list.map(d=>`
  <div class="card" data-id="${d.id}">
    <div class="name">${esc(d.name)}</div>
    <div class="meta">${esc(d.model)} &middot; ${esc(d.host)}</div>
    <div class="now">${d.app?`<b>${esc(d.app)}</b>`:'Idle'}${d.title?' &middot; '+esc(d.title):''}
      ${d.player_state&&d.player_state!=='UNKNOWN'?`<span class="meta"> &middot; ${esc(d.player_state.toLowerCase())} ${d.duration?fmt(d.current_time)+' / '+fmt(d.duration):''}</span>`:''}</div>
    <div class="row">
      <button data-a="play">&#9654; Play</button><button data-a="pause">&#10074;&#10074; Pause</button>
      <button data-a="stop">&#9632; Stop</button><button data-a="quit" title="Close the app on the TV">Close app</button>
    </div>
    <div class="row" style="margin-top:10px">
      <button data-a="mute">${d.muted?'Unmute':'Mute'}</button>
      <input type="range" min="0" max="100" value="${Math.round((d.volume||0)*100)}" data-a="volume">
      <span class="meta vol">${Math.round((d.volume||0)*100)}%</span>
    </div>
    <div class="row" style="margin-top:10px">
      <input placeholder="Paste a media URL (.mp4, .mp3, .m3u8 ...)" class="url"><button class="pri" data-a="cast">Cast</button>
    </div>
  </div>`).join('');
}
async function refresh(){if(dragging)return;try{render(await api('/api/devices'))}catch(e){}}
async function busy(btn,fn){btn.disabled=true;try{await fn()}catch(e){msg(e.message,true)}finally{btn.disabled=false}}
$('#scan').onclick=e=>busy(e.target,async()=>{msg('Scanning, about 6 seconds...');const l=await api('/api/scan',{});render(l);msg(l.length?`Found ${l.length} device(s).`:'Nothing found. Check the PC is on the same Wi-Fi, or add the IP below.')});
$('#addip').onclick=e=>busy(e.target,async()=>{msg('Connecting...');render(await api('/api/add_host',{host:$('#ip').value}));msg('')});
$('#list').addEventListener('click',e=>{
  const b=e.target.closest('button[data-a]');if(!b)return;
  const card=b.closest('.card'),id=card.dataset.id,a=b.dataset.a;let body={};
  if(a==='mute')body={muted:b.textContent==='Mute'};
  if(a==='cast'){body={url:card.querySelector('.url').value};if(!body.url){msg('Paste a URL first.',true);return}msg('Starting...')}
  busy(b,async()=>{await api(`/api/device/${id}/${a}`,body);msg('');refresh()});
});
$('#list').addEventListener('input',e=>{if(e.target.dataset.a==='volume'){dragging=true;e.target.parentNode.querySelector('.vol').textContent=e.target.value+'%'}});
$('#list').addEventListener('change',e=>{
  if(e.target.dataset.a!=='volume')return;const id=e.target.closest('.card').dataset.id;
  api(`/api/device/${id}/volume`,{level:e.target.value/100}).catch(x=>msg(x.message,true)).finally(()=>{dragging=false});
});
refresh();setInterval(()=>{if(!document.activeElement?.classList.contains('url'))refresh()},3000);
$('#scan').click();
</script></body></html>"""


def main():
    ap = argparse.ArgumentParser(description="Local Chromecast remote")
    ap.add_argument("--lan", action="store_true", help="allow phones on your Wi-Fi to open the remote")
    ap.add_argument("--port", type=int, default=PORT)
    ap.add_argument("--host", action="append", default=[], help="Chromecast IP to connect to directly (repeatable)")
    ap.add_argument("--no-browser", action="store_true")
    args = ap.parse_args()
    known_hosts.extend(args.host)
    bind = "0.0.0.0" if args.lan else "127.0.0.1"
    server = ThreadingHTTPServer((bind, args.port), Handler)
    url = f"http://localhost:{args.port}"
    print(f"Chromecast Remote running at {url}  (Ctrl+C to quit)")
    if args.lan:
        print("LAN mode: open http://<this PC's IP>:%d on your phone." % args.port)
    if not args.no_browser:
        threading.Timer(0.8, webbrowser.open, [url]).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        if browser is not None:
            browser.stop_discovery()


if __name__ == "__main__":
    main()
