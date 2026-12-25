#!/usr/bin/env python3
"""Live local view of masir plans.

Serves every plan in a folder (default docs/plans) as cards, on 127.0.0.1 only. The open page
checks its plan every 2 seconds while it is visible and redraws itself when the file changes,
so no tokens are spent on a new widget.

Outside the chat a button cannot send a message, so it copies the message to the clipboard;
paste it in the conversation with Claude.

Standard library only. Read-only: it never writes the plan files or the repository.

    python plan_server.py [PLANS_DIR] [--port 8765]
"""
import argparse
import hashlib
import html
import os
import re
import subprocess
import sys
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import quote, unquote

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import plan_progress as pp  # noqa: E402

NAME = re.compile(r"^[\w.-]+$")
HOST = re.compile(r"^(localhost|127\.0\.0\.1)(:\d+)?$", re.I)


def folder_id(folder):
    """Tells a second start of the same project from another project, without giving the path away."""
    return hashlib.sha256(os.path.normcase(os.path.realpath(folder)).encode()).hexdigest()[:16]


def running_id(port):
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/id", timeout=2) as r:
            return r.read(64).decode("ascii", "replace")
    except (OSError, ValueError):
        return ""


class Plans:
    def __init__(self, folder):
        self.folder = folder
        self.root = self.git("rev-parse", "--show-toplevel").strip()
        logs = self.git("rev-parse", "--git-path", "logs/HEAD").strip()
        self.head_log = os.path.join(folder, logs) if logs else ""
        self.project = os.path.basename(self.root or folder)
        self.id = folder_id(folder)

    def git(self, *args):
        """Output of a read-only git command, or '' when git or the repository is missing."""
        try:
            r = subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=self.folder, capture_output=True, timeout=5,
                               env={**os.environ, "GIT_OPTIONAL_LOCKS": "0"},
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            return r.stdout.decode("utf-8", "replace") if r.returncode == 0 else ""
        except (OSError, subprocess.SubprocessError):
            return ""

    def names(self):
        return sorted(f[:-3] for f in os.listdir(self.folder) if f.endswith(".md") and NAME.match(f[:-3]))

    def path(self, name):
        p = os.path.join(self.folder, name + ".md")
        return p if NAME.match(name) and os.path.isfile(p) else None

    def stamp(self, *names):
        """'plans|last commit', from file times only: no process per check."""
        parts = []
        for p in [self.path(n) for n in names] + [self.head_log]:
            try:
                st = os.stat(p) if p else None
                parts.append(f"{st.st_mtime_ns}-{st.st_size}" if st else "-")
            except OSError:
                parts.append("-")
        return ".".join(parts[:-1]) + "|" + parts[-1]

    def commits_since(self, name):
        """Commits of the whole project after the one that last changed this plan, newest first (31 = more than 30)."""
        last = self.git("log", "-1", "--format=%H", "--", name + ".md").strip()
        if not last:
            return []
        out = self.git("log", "-31", "--format=%h%x1f%as%x1f%s", f"{last}..HEAD", "--", ":/", ":(top,exclude)*.md")
        return [tuple(x.split("\x1f", 2)) for x in out.splitlines() if x.count("\x1f") >= 2]

    def read(self, name):
        plan = pp.parse(self.path(name))
        if not plan["main"]:
            raise ValueError("no items under the main plan heading")
        return plan

    def one(self, name):
        plan = self.read(name)
        cards = pp.Cards(plan, full=True)
        return plan, cards, cards.render(self.commits_since(name), pp.check(plan))

    def index(self):
        """(language, cards of every plan): the ones that wait for the owner are easy to see, closed ones come last."""
        found = []
        for n in self.names():
            try:
                found.append((n, self.read(n)))
            except (OSError, ValueError):  # not a plan, or a file being written
                continue
        lang = found[0][1]["lang"] if found else "en"
        rows = []
        for n, plan in sorted(found, key=lambda x: x[1]["closed"]):
            c = pp.Cards(plan, full=True)
            rows.append(f'<li data-key="{html.escape(n)}" data-v="{c.n(pp.count(plan["main"])["done"])}">'
                        f'<a class="card" dir="{c.T["dir"]}" href="/p/{quote(n)}">{c.ring(pp.count(plan["main"])["pct"], 60)}'
                        f'<div class="grow"><div class="ttl">{html.escape(pp.plain(plan["title"]))}</div>'
                        f'<div class="k">{c.facts()}</div>{c.now()}{c.waiting(link=False)}</div></a></li>')
        P = pp.PAGE_TEXT[lang]
        return lang, (f'<div class="pp" dir="{pp.TEXT[lang]["dir"]}"><div class="hd"><h1 class="v">{P["plans"]}</h1></div>'
                      f'<ul class="plans">{"".join(rows) or "<li>" + P["none"] + "</li>"}</ul></div>')


def make_handler(plans):
    class Handler(BaseHTTPRequestHandler):
        def reply(self, code, body, ctype="text/html"):
            data = body.encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", ctype + "; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *a):  # quiet: the page asks every 2 s
            pass

        def do_GET(self):
            try:
                self.route()
            except (BrokenPipeError, ConnectionError):  # the page was closed meanwhile
                pass

        def route(self):
            # a web page elsewhere must not read private plans through a name that points to 127.0.0.1
            if not HOST.match(self.headers.get("Host", "")):
                return self.reply(403, "local use only", "text/plain")
            parts = [x for x in unquote(self.path.split("?", 1)[0]).split("/") if x]
            kind, name = (parts + ["", ""])[:2]
            if parts == ["id"]:
                return self.reply(200, plans.id, "text/plain")
            if len(parts) > 2 or kind not in ("", "p", "frag", "stamp"):
                return self.reply(404, "not found", "text/plain")
            if name and not plans.path(name):
                return self.reply(404, "plan not found", "text/plain")
            stamp = plans.stamp(*([name] if name else plans.names()))
            if kind == "stamp":
                return self.reply(200, stamp, "text/plain")
            messages = None
            project = f"<bdi>{html.escape(plans.project)}</bdi>"
            try:
                if name:
                    plan, cards, body = plans.one(name)
                    lang, title, messages = plan["lang"], plan["title"], cards.messages()
                    bar = f'<a href="/">{pp.PAGE_TEXT[lang]["all"]}</a> · {project}'
                else:
                    lang, body = plans.index()
                    title, bar = f'{pp.PAGE_TEXT[lang]["plans"]} · {plans.project}', project
            except (OSError, ValueError) as ex:  # the page keeps its last good view
                return self.reply(500, f"could not read the plan: {ex}", "text/plain")
            if kind == "frag":
                return self.reply(200, body)
            self.reply(200, pp.render_page(title, body, lang, bar, messages, quote(name), stamp, live=True))
    return Handler


class Server(ThreadingHTTPServer):
    daemon_threads = True
    # On Windows address reuse lets two servers share one port, and one project would show the other's plans.
    allow_reuse_address = os.name != "nt"


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("folder", nargs="?", default=os.path.join("docs", "plans"))
    ap.add_argument("--port", type=int, default=8765)
    a = ap.parse_args()
    folder = os.path.abspath(a.folder)
    if not os.path.isdir(folder):
        print(f"No such folder: {folder}", file=sys.stderr)
        return 1
    try:
        srv = Server(("127.0.0.1", a.port), make_handler(Plans(folder)))
    except OSError as ex:
        if running_id(a.port) == folder_id(folder):
            print(f"Already running for this folder: open http://127.0.0.1:{a.port}/ (no need for another port)")
            return 0
        print(f"Port {a.port} is not free ({ex}). Another project may be using it: choose another --port.", file=sys.stderr)
        return 1
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print(f"masir live plans: http://127.0.0.1:{a.port}/  ({folder})", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
