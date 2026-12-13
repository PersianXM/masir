#!/usr/bin/env python3
"""Live local view of masir plans.

Serves every plan in a folder (default docs/plans) as the same cards as the chat
widget, on 127.0.0.1 only. The open page checks the plan file every 2 seconds and
redraws itself when the file changes, so no tokens are spent on a new widget.

Outside Claude a button cannot send a message, so it copies the message to the
clipboard instead; paste it in the conversation with Claude.

Standard library only. Read-only: it never writes the plan files.

    python plan_server.py [PLANS_DIR] [--port 8765]
"""
import argparse
import html
import os
import re
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import plan_progress as pp  # noqa: E402

NAME = re.compile(r"^[\w.-]+$")

SHIM = """
:root{--surface-2:#FFFFFF;--text-primary:#141413;--text-secondary:#5E5D59;--text-muted:#8A8983;
--border:rgba(20,20,19,.12);--border-strong:rgba(20,20,19,.28);--bg-neutral:#E6E3D9;--radius:8px;
--page:#F0EEE6;color-scheme:light}
@media (prefers-color-scheme:dark){:root{--surface-2:#262624;--text-primary:#F0EEE6;--text-secondary:#B0AEA5;
--text-muted:#8A8983;--border:rgba(240,238,230,.13);--border-strong:rgba(240,238,230,.3);--bg-neutral:#3A3935;
--page:#1C1C1A;color-scheme:dark}}
html,body{margin:0;background:var(--page);color:var(--text-primary)}
body{font-family:Vazirmatn,"Segoe UI",Tahoma,sans-serif}
main{max-width:860px;margin:0 auto;padding:18px 20px 56px}
.sr-only{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
button{font:inherit}
.bar{direction:rtl;display:flex;align-items:center;gap:10px;font-size:12px;color:var(--text-secondary);margin-bottom:6px}
.bar a{color:var(--text-secondary);text-decoration:none}.bar a:hover{color:var(--text-primary)}
.live{margin-right:auto;display:inline-flex;align-items:center;gap:6px}
.dot{width:8px;height:8px;border-radius:50%;background:#6B7F4E}.off .dot{background:#B5453A}
#toast{position:fixed;bottom:18px;left:50%;transform:translateX(-50%);direction:rtl;background:#141413;color:#F0EEE6;
font-size:13px;padding:8px 14px;border-radius:10px;opacity:0;transition:opacity .2s;pointer-events:none}
#toast.on{opacity:1}
.list{direction:rtl;list-style:none;padding:0;margin:12px 0}
.list li{background:var(--surface-2);border:.5px solid var(--border);border-radius:12px;margin-bottom:10px}
.list a{display:flex;align-items:center;gap:14px;padding:12px 16px;color:var(--text-primary);text-decoration:none}
.list .pct{font-size:20px;font-weight:600;color:#6B7F4E;min-width:56px}
.list .k{font-size:12px;color:var(--text-secondary)}
h1{direction:rtl;font-family:Georgia,serif;font-weight:500;font-size:26px;margin:8px 0}
"""

JS = r"""
let stamp = %(stamp)s;
const name = %(name)s;
const toastEl = document.getElementById('toast');
function toast(t){toastEl.textContent=t;toastEl.classList.add('on');clearTimeout(toast.t);toast.t=setTimeout(()=>toastEl.classList.remove('on'),2600);}
window.sendPrompt = function(text){
  const ok = () => toast('پیام کپی شد؛ در گفتگو با Claude بچسبانید و بفرستید');
  if (navigator.clipboard && window.isSecureContext) {
    navigator.clipboard.writeText(text).then(ok, () => fallback(text, ok));
  } else { fallback(text, ok); }
};
function fallback(text, ok){
  const ta=document.createElement('textarea');ta.value=text;ta.style.position='fixed';ta.style.opacity='0';
  document.body.appendChild(ta);ta.select();
  try{document.execCommand('copy');ok();}catch(e){toast('کپی نشد؛ متن را از اینجا بردارید: '+text.slice(0,60)+'…');}
  ta.remove();
}
const liveEl = document.getElementById('live'), timeEl = document.getElementById('when');
function stampNow(){timeEl.textContent=new Date().toLocaleTimeString('fa-IR',{hour:'2-digit',minute:'2-digit',second:'2-digit'});}
async function poll(){
  try{
    const s = await (await fetch('/stamp/'+name,{cache:'no-store'})).text();
    liveEl.classList.remove('off');
    if (s !== stamp) {
      const r = await fetch('/frag/'+name,{cache:'no-store'});
      if (r.ok) { document.getElementById('root').innerHTML = await r.text(); stamp = s; stampNow(); toast('پلن تازه شد'); }
    }
  }catch(e){ liveEl.classList.add('off'); }
  setTimeout(poll, 2000);
}
stampNow(); setTimeout(poll, 2000);
"""

PAGE = """<!DOCTYPE html>
<html lang="fa"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/@tabler/icons-webfont@3/dist/tabler-icons.min.css">
<style>{shim}</style></head>
<body><main>
<div class="bar"><a href="/">همهٔ پلن‌ها</a><span class="live" id="live"><span class="dot"></span>زنده · آخرین بررسی <span id="when"></span></span></div>
<div id="root">{body}</div>
</main><div id="toast" role="status" aria-live="polite"></div>
<script>{js}</script></body></html>"""


def plan_path(folder, name):
    if not NAME.match(name):
        return None
    p = os.path.join(folder, name + ".md")
    return p if os.path.isfile(p) else None


def stamp(path):
    st = os.stat(path)
    return f"{st.st_mtime_ns}-{st.st_size}"


def plans(folder):
    out = []
    for f in sorted(os.listdir(folder)):
        if not f.endswith(".md"):
            continue
        p = os.path.join(folder, f)
        try:
            plan = pp.parse(p)
            if not plan["main"]:
                continue
            out.append((f[:-3], plan["title"], pp.count(plan["main"]), plan["updated"]))
        except Exception:  # a file mid-edit or not a plan: skip it
            continue
    return out


def make_handler(folder):
    class H(BaseHTTPRequestHandler):
        def send(self, code, body, ctype="text/html; charset=utf-8"):
            data = body.encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *a):  # quiet: the page polls every 2 s
            pass

        def do_GET(self):
            path = unquote(self.path.split("?", 1)[0])
            parts = [x for x in path.split("/") if x]
            e = html.escape
            if not parts:
                rows = "".join(
                    f'<li><a href="/p/{e(n)}"><span class="pct">{pp.fa(c["pct"])}٪</span>'
                    f'<span><b>{e(t)}</b><br><span class="k">{pp.fa(c["done"])} از {pp.fa(c["total"])} انجام'
                    f'{" · " + e(pp.short_date(u)) if u else ""}</span></span></a></li>'
                    for n, t, c, u in plans(folder))
                body = f'<h1>پلن‌ها</h1><ul class="list">{rows or "<li>هیچ پلنی پیدا نشد</li>"}</ul>'
                js = "window.sendPrompt=()=>{};"
                return self.send(200, PAGE.format(title="پلن‌ها", shim=SHIM, body=body, js=js)
                                 .replace('<span class="live" id="live"><span class="dot"></span>زنده · آخرین بررسی <span id="when"></span></span>', ''))
            if len(parts) == 2 and parts[0] in ("p", "frag", "stamp"):
                p = plan_path(folder, parts[1])
                if not p:
                    return self.send(404, "plan not found", "text/plain; charset=utf-8")
                if parts[0] == "stamp":
                    return self.send(200, stamp(p), "text/plain; charset=utf-8")
                try:
                    st = stamp(p)
                    plan = pp.parse(p)
                    frag = pp.render_widget(plan)
                except Exception as ex:  # keep the last good view in the page
                    return self.send(500, f"could not read the plan: {ex}", "text/plain; charset=utf-8")
                if parts[0] == "frag":
                    return self.send(200, frag)
                js = JS % {"stamp": repr(st), "name": repr(parts[1])}
                return self.send(200, PAGE.format(title=e(plan["title"]), shim=SHIM, body=frag, js=js))
            return self.send(404, "not found", "text/plain; charset=utf-8")
    return H


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("folder", nargs="?", default=os.path.join("docs", "plans"))
    ap.add_argument("--port", type=int, default=8765)
    a = ap.parse_args()
    folder = os.path.abspath(a.folder)
    if not os.path.isdir(folder):
        print(f"No such folder: {folder}", file=sys.stderr)
        return 1
    srv = ThreadingHTTPServer(("127.0.0.1", a.port), make_handler(folder))
    print(f"masir live plans: http://127.0.0.1:{a.port}/  ({folder})", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
