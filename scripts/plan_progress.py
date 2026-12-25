"""Read a docs/plans/<name>.md file: count progress, check the file, render the cards.

Usage:
  python plan_progress.py PLAN.md                   # text summary
  python plan_progress.py PLAN.md --check           # problems in the file (exit code 1 on errors)
  python plan_progress.py PLAN.md --json            # numbers as JSON
  python plan_progress.py PLAN.md --html OUT.html   # self-contained card page
  python plan_progress.py PLAN.md --widget OUT.html # chat widget: open work with buttons

Status marks: [x] done, [~] in progress, [ ] not started, [?] owner decision, [!] owner action.
The views follow the plan's language: "## Main plan" gives English, left to right;
«## پلن اصلی» gives Persian, right to left.

Read-only on PLAN.md. Standard library only.
"""
import argparse
import html
import json
import os
import re
import sys
import zlib

VIEW = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "view")
TO_LATIN = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
TO_FA = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
ITEM = re.compile(r"^(\s*)(?:[-*+]|(\d+)[.)])\s+\[([ xX~?!])\]\s+(.*)$")
LOOKS_LIKE_ITEM = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s*\[(?:[^\]]{0,3}|done|todo|doing|wip|blocked|skipped|in progress)\](?![(\[:])", re.I)
BULLET = re.compile(r"^[\u200e\u200f]*(?:[-*+]|\d+[.)])\s+")
CLOSED = re.compile(r"(?:وضعیت|status):\s*(?:بسته(?: شد)?|closed)(?=$|\s*[(،,.\d])")
NEEDS = re.compile(r"(?:پس از|بعد از|وابسته به|after|depends on|blocked by)\s+(?:(?:تصمیم|مورد|گام|decision|item|step)\s+)?"
                   r"(\d+(?:\.\d+)+(?:\s*(?:،|,|و|and)\s*\d+(?:\.\d+)+)*)", re.I)
STATUS = {"x": "done", "X": "done", "~": "doing", " ": "todo", "?": "wait", "!": "act"}
HEADS = {
    "main": ("پلن اصلی", "main plan"),
    "side": ("شاخه‌های فرعی", "شاخه های فرعی", "side branches"),  # old plans only
    "now": ("الان کجاییم", "where we are"),
    "wait": ("منتظر مالک", "waiting for the owner"),
}
NEW_TAG = re.compile(r"\s*\((?:گام تازه|new step)([^()]*)\)", re.I)
NUMBER = re.compile(r"\s*(\d+(?:\.\d+)*)[.)]?(?=\s|$)")
ICON = {"done": "circle-check", "doing": "clock", "todo": "circle", "wait": "user-question", "act": "hand-finger"}

TEXT = {
    "fa": {
        "dir": "rtl", "locale": "fa-IR", "pct": "٪", "progress": "پیشرفت",
        "pill": {"done": "کامل", "doing": "در حال کار", "todo": "مانده",
                 "wait": "منتظر تصمیم شما", "act": "منتظر اقدام شما"},
        "of": "{0} از {1} انجام", "added": "{0} گام در حین کار اضافه شد", "updated": "به‌روز: {0}",
        "waiting": "منتظر شما:", "wait": "{0} تصمیم", "act": "{0} کار", "new": "تازه", "new_tip": "گام تازه {0}",
        "side": "فرعی", "side_title": "شاخه‌های فرعی", "folded": "{0} مورد انجام‌شده", "notes": "{0} یادداشت", "more": "{0} خط دیگر در فایل پلن",
        "needs": "پس از {0}", "needs_tip": "تا پایان {0} صبر می‌کند", "old_wait": "بخش «منتظر مالک» در فایل: {0} خط", "closed": "بسته",
        "plan": "پلن {0}", "item": "مورد {0}", "under": "موردی زیر {0}", "side_item": "مورد فرعی از {0}", "side_loose": "مورد فرعی",
        "commits": "{0} commit در کل پروژه پس از آخرین تغییر این فایل", "problems": "{0} نکته در فایل پلن",
        "legend": {"here": "همین‌جا", "go": "جلسهٔ جدید", "wait": "تصمیم در جلسهٔ جدید", "act": "انجام دادم، جلسهٔ جدید"},
        # per kind: label here, message here, label new session, message new session
        "msg": {
            "go": ["ادامه همین‌جا", "{r} را همین‌جا ادامه بده",
                   "ادامه در جلسهٔ جدید", "{r} را در یک جلسهٔ جدید ادامه بده"],
            "wait": ["تصمیم همین‌جا", "{r}: تصمیم را همین‌جا بگیریم",
                     "تصمیم در جلسهٔ جدید", "{r}: تصمیم را در یک جلسهٔ جدید بگیریم"],
            "act": ["انجام دادم، ادامه همین‌جا", "{r} را انجام دادم؛ همین‌جا ادامه بده",
                    "انجام دادم، ادامه در جلسهٔ جدید", "{r} را انجام دادم؛ در یک جلسهٔ جدید ادامه بده"],
        },
    },
    "en": {
        "dir": "ltr", "locale": "en-GB", "pct": "%", "progress": "Progress",
        "pill": {"done": "complete", "doing": "in progress", "todo": "not started",
                 "wait": "waiting for your decision", "act": "waiting for your action"},
        "of": "{0} of {1} done", "added": "{0} added along the way", "updated": "updated {0}",
        "waiting": "Waiting for you:", "wait": "{0} to decide", "act": "{0} to do", "new": "new", "new_tip": "New step {0}",
        "side": "side", "side_title": "Side branches", "folded": "{0} done", "notes": "Notes: {0}", "more": "{0} more lines in the plan file",
        "needs": "after {0}", "needs_tip": "Waits until {0} is done", "old_wait": "“Waiting for the owner” section in the file, lines: {0}", "closed": "closed",
        "plan": "Plan {0}", "item": "item {0}", "under": "an item under {0}", "side_item": "side item from {0}", "side_loose": "side item",
        "commits": "Commits in the whole project since this file last changed: {0}", "problems": "Notes on the plan file: {0}",
        "legend": {"here": "continue here", "go": "new session", "wait": "decide in a new session", "act": "done, new session"},
        "msg": {
            "go": ["Continue here", "{r}: continue here",
                   "Continue in a new session", "{r}: continue in a new session"],
            "wait": ["Decide here", "{r}: let's decide here",
                     "Decide in a new session", "{r}: let's decide in a new session"],
            "act": ["Done, continue here", "{r}: I did this, continue here",
                    "Done, continue in a new session", "{r}: I did this, continue in a new session"],
        },
    },
}


# ---------- reading ----------

def norm(s):
    return s.translate(TO_LATIN)


def clean(text):
    return re.sub(r"\*\*(.+?)\*\*", r"\1", text).strip()


def plain(text):
    return text.replace("`", "")


def section_of(title):
    t = title.strip().lower().replace("\u200c", "")
    for key, heads in HEADS.items():
        if any(t.startswith(h.replace("\u200c", "")) for h in heads):
            return key
    return None


def parse(path):
    with open(path, encoding="utf-8-sig") as f:
        plan = parse_text(f.read())
    parts = os.path.abspath(path).replace("\\", "/").split("/")
    plan["file"] = "/".join(parts[-3:] if parts[-3:-1] == ["docs", "plans"] else parts[-1:])
    return plan


def parse_text(text):
    """Every line of the main plan ends up in an item, in an item's notes, or in plan["problems"]."""
    plan = {"title": "", "file": "", "goal": "", "updated": "", "closed": False, "lang": "fa", "now": [], "wait": [],
            "main": [], "side": [], "tree": {}, "problems": []}
    sec, headed, fence, comment, stack, last = None, False, None, 0, [], None
    for no, line in enumerate(text.splitlines(), 1):
        s = line.strip()
        if comment or (s.startswith("<!--") and not fence):
            comment = 0 if "-->" in s else comment or no
            continue
        mark = s[:3] if s[:3] in ("```", "~~~") else ""
        if mark and (not fence or fence[0] == mark):
            if not fence and sec in ("main", "side") and stack:
                plan["problems"].append(("warn", no, "a code block inside the plan is not shown in the views"))
            fence = None if fence else (mark, no)
            last = None
            continue
        if fence:
            m = re.match(r"class\s+([\w,\s]+?)\s+(\w+)\s*;?$", s)  # Mermaid: class M1,M2 done
            if m:
                for name in re.split(r"[,\s]+", m.group(1)):
                    plan["tree"][name] = m.group(2)
            continue
        if line.startswith("# ") and not plan["title"]:
            plan["title"] = clean(line[2:])
            continue
        if line.startswith("## "):
            sec, headed, stack, last = section_of(line[3:]), True, [], None
            if sec == "main":
                plan["lang"] = "en" if re.search(r"[a-z]", line[3:], re.I) else "fa"
            continue
        low = s.lower().replace("*", "")
        if not headed:
            if not plan["goal"] and (low.startswith("هدف نهایی") or low.startswith("goal")) and ":" in s:
                plan["goal"] = clean(s.split(":", 1)[1].strip().strip("*"))
            if not plan["updated"] and (low.startswith("آخرین به‌روزرسانی") or low.startswith("last updated")) and ":" in s:
                plan["updated"] = clean(s.split(":", 1)[1].strip().strip("*"))
            if CLOSED.match(low):
                plan["closed"] = True
        if not s:
            last = None
            continue
        if sec in ("now", "wait"):
            plan[sec].append(clean(BULLET.sub("", s)))
            continue
        if sec not in ("main", "side"):
            continue
        indent = len(line.expandtabs(4)) - len(line.expandtabs(4).lstrip())
        m = ITEM.match(line)
        if m:
            words = clean(m.group(4))
            if m.group(2) and not item_no(words):  # "1. [ ] Cart": the list number is the item's number
                words = f"{m.group(2)}. {words}"
            node = {"status": STATUS[m.group(3)], "text": words, "children": [], "notes": [], "line": no, "indent": indent}
            while stack and stack[-1]["indent"] >= indent - 1:  # one stray space is not a new level
                stack.pop()
            (stack[-1]["children"] if stack else plan[sec]).append(node)
            stack.append(node)
            last = node
        elif LOOKS_LIKE_ITEM.match(line):
            plan["problems"].append(("error", no, "not counted, unknown mark: " + s[:60]))
            last = None
        elif last and indent and not BULLET.match(s):  # a wrapped line belongs to the line above it
            if last["notes"]:
                last["notes"][-1][1] += " " + clean(s)
            else:
                last["text"] += " " + clean(s)
        else:
            owner = next((n for n in reversed(stack) if n["indent"] < indent), None)
            if owner:
                owner["notes"].append([indent - owner["indent"], clean(BULLET.sub("", s).strip("\u200e\u200f"))])
                last = owner
            elif not re.fullmatch(r"[-*_]{3,}", s):
                plan["problems"].append(("warn", no, "not shown in the views, it belongs to no item: " + s[:60]))
    for start, what in ((fence and fence[1], "code block"), (comment, "comment")):
        if start:
            plan["problems"].append(("error", start, what + " is never closed: everything after it is ignored"))
    return plan


def item_no(text):
    m = NUMBER.match(norm(text))
    return m.group(1) if m else None


# ---------- counting ----------

def leaves(nodes):
    for n in nodes:
        if n["children"]:
            yield from leaves(n["children"])
        else:
            yield n


def walk(nodes):
    for n in nodes:
        yield n
        yield from walk(n["children"])


def count(nodes):
    c = {"done": 0, "doing": 0, "todo": 0, "wait": 0, "act": 0}
    for n in leaves(nodes):
        c[n["status"]] += 1
    c["total"] = sum(c.values())
    # never round up to 100 while something is open
    c["pct"] = min(round(100 * c["done"] / c["total"]), 99 if c["done"] < c["total"] else 100) if c["total"] else 0
    return c


def step_state(step, c):
    if c["total"] and c["done"] == c["total"]:
        return "done"
    if step["status"] in ("wait", "act"):
        return step["status"]
    if c["done"] or c["doing"] or step["status"] == "doing":
        return "doing"
    return "todo"


def new_step(text):
    """('text without the tag', 'from 2.9, 2026-12-12') for a step found on the way, else (text, None)."""
    m = NEW_TAG.search(text)
    if not m:
        return text, None
    return (text[:m.start()] + text[m.end():]).strip(), m.group(1).strip(" ،,")


def count_new(nodes):
    return sum(1 for n in walk(nodes) if new_step(n["text"])[1] is not None)


def origin_step(text):
    """Origin item of an old side branch: '2.9' from '— از ۲.۹' (or 'کنار ۲.۸'), else None."""
    m = (re.search(r"(?:—|-)\s*(?:از|from)\s*(\d+(?:\.\d+)*)", norm(text))
         or re.search(r"(?:کنار|beside)\s*(\d+(?:\.\d+)*)", norm(text)))
    return m.group(1) if m else None


def open_needs(node, plan):
    """Numbers of the unfinished items this one says it comes after ('پس از ۲.۹', 'depends on 2.3')."""
    named = {n for m in NEEDS.finditer(norm(node["text"])) for n in re.findall(r"\d+(?:\.\d+)+", m.group(1))}
    own = item_no(node["text"]) or ""
    return [no for x in walk(plan["main"]) for no in [item_no(x["text"])]
            if no in named and no != own and not own.startswith(no + ".") and not all_done(x)]


def summary(plan):
    return {"title": plan["title"], "goal": plan["goal"], "updated": plan["updated"], "closed": plan["closed"],
            "main": count(plan["main"]), "side": count(plan["side"]), "now": plan["now"], "waiting": plan["wait"],
            "steps": [{"step": s["text"], "status": s["status"], **count([s])} for s in plan["main"]]}


# ---------- checking ----------

def check(plan):
    """[(level, line, message)]: 'error' makes the numbers wrong, 'warn' makes the plan harder to trust or read."""
    out = list(plan["problems"])

    def warn(line, msg):
        out.append(("warn", line, msg))

    if not plan["main"]:
        out.append(("error", 0, "no items under «پلن اصلی» / Main plan"))
    for key, name in (("title", "title"), ("goal", "fixed goal"), ("now", "«الان کجاییم» / Where we are")):
        if not plan[key]:
            warn(0, f"no {name}")
    if not re.search(r"\d{4}-\d{2}-\d{2}", norm(plan["updated"])):
        warn(0, "no date in «آخرین به‌روزرسانی» / Last updated")
    if plan["wait"]:
        warn(0, "old «منتظر مالک» / Waiting for the owner section: a second list that goes stale. "
                "Move what is still open into [?] and [!] items")
    if plan["now"] and len(short_now(plan["now"], 999)) > 90:
        warn(0, "the first sentence of «الان کجاییم» / Where we are is longer than 90 characters")
    seen = {}
    for n in walk(plan["main"]):
        no, text = item_no(n["text"]), n["text"]
        name = no or plain(text)[:40]
        if no:
            if no in seen:
                warn(n["line"], f"number {no} is already used on line {seen[no]}")
            seen.setdefault(no, n["line"])
        if not all_done(n) and split_text(headline(text)[1])[0].endswith("…"):
            warn(n["line"], f"{name}: the first clause is too long for a headline and is cut in the views")
        if n["children"]:
            c = count([n])
            if n["status"] == "done" and c["done"] < c["total"]:
                warn(n["line"], f"{name} is ticked but {c['total'] - c['done']} item(s) under it are open")
            elif n["status"] != "done" and c["done"] == c["total"]:
                warn(n["line"], f"everything under {name} is done but it is not ticked")
            continue
        body = re.sub(r"^[\d.)\s]+", "", norm(text))
        if n["status"] == "done" and not n["notes"] and not re.search(r"[(`]|\d{4}-\d{2}-\d{2}| — ", new_step(text)[0]):
            warn(n["line"], f"{name} is ticked without evidence")
        if n["status"] == "wait" and not re.match(r"(تصمیم شما|your decision)", body, re.I):
            warn(n["line"], f"{name} should start with «تصمیم شما: …» / Your decision: …")
        if n["status"] == "act" and not re.match(r"(کار شما|your action)", body, re.I):
            warn(n["line"], f"{name} should start with «کار شما: …» / Your action: …")
    for s in plan["main"]:
        no = item_no(s["text"])
        drawn, real = plan["tree"].get(f"M{no}"), step_state(s, count([s]))
        if drawn and ("wait" if real == "act" else real) != drawn and {drawn, real} & {"done", "todo"}:
            warn(s["line"], f"the tree draws step {no} as '{drawn}' but its items say '{real}'")
    return sorted(out, key=lambda p: (p[0] != "error", p[1]))


# ---------- wording ----------

def num(n, lang):
    return str(n).translate(TO_FA) if lang == "fa" else str(n)


def short_date(updated):
    """'2026-12-10 (۱۹ آذر ۱۴۰۵؛ …)، …' -> '2026-12-10 · ۱۹ آذر ۱۴۰۵'."""
    d = re.search(r"\d{4}-\d{2}-\d{2}", updated)
    j = re.search(r"\(([۰-۹]{1,2} \S+ [۰-۹]{4})", updated)
    return " · ".join(x for x in (d and d.group(0), j and j.group(1)) if x) or plain(updated)[:30]


def short_now(lines, limit=90):
    """First sentence of «الان کجاییم» / Where we are, plain and short."""
    if not lines:
        return ""
    t = re.split(r"\.(?:\s|$)", plain(lines[0]), maxsplit=1)[0].strip()
    return t if len(t) <= limit else t[:limit - 1].rstrip() + "…"


SOURCE = re.compile(r"\s*\(([^()]*(?:/|\.md|\d{4}-\d{2}-\d{2})[^()]*)\)")


def step_title(text):
    """Main-step title for a card: no file paths, sources or dates in brackets."""
    return SOURCE.sub("", plain(text.split(" — ")[0])).strip()


def plan_name(plan):
    t = re.sub(r"^(?:پلن|plan)\s*:\s*", "", plain(plan["title"]), flags=re.I).strip()
    return re.sub(r"\s*\([^()]*\)\s*$", "", t) or t


def headline(text):
    """(number or None, the text after it without the new-step tag)"""
    t = new_step(text)[0]
    m = NUMBER.match(norm(t))
    return (m.group(1), t[m.end():].strip()) if m else (None, t)


def split_text(text, limit=110):
    """(headline, rest): a long item becomes one readable line, and the rest opens on request.
    Cuts at « — », else at the end of a sentence or clause outside brackets, else at a word."""
    t = plain(text).strip()
    cut = t.find(" — ")
    if 0 < cut <= limit:
        return t[:cut], t[cut + 3:].strip()
    if len(t) <= limit:
        return t, ""
    depth = 0
    for i, ch in enumerate(t[:limit]):
        depth += (ch in "([«") - (ch in ")]»")
        if i >= (45 if ch == ":" else 20) and depth <= 0 and ch in ".؛;:" and t[i + 1:i + 2] == " ":
            return t[:i], t[i + 1:].strip()
    at = t[:limit].rfind(" ") if " " in t[:limit] else limit
    bracket = t[:at].rfind("(")
    if bracket >= 20 and ")" not in t[bracket:at]:
        at = bracket  # do not stop inside a bracket
    return t[:at].rstrip("،,؛;:( ") + "…", "…" + t[at:].strip()


# ---------- cards (chat widget and page) ----------

def asset(name):
    with open(os.path.join(VIEW, name), encoding="utf-8") as f:
        return f.read()


def small(css_or_js):
    """Drop comments and line breaks: the widget is sent as tokens."""
    t = re.sub(r"/\*.*?\*/", "", css_or_js, flags=re.S)
    return re.sub(r"\n\s*", "\n", t).strip()


def all_done(n):
    return n["status"] not in ("wait", "act") and all(x["status"] == "done" for x in leaves([n]))


class Cards:
    """full=True: the page (done work folded, details open on request, hooks for the live script).
    full=False: the chat widget, open work only, because every character of it costs tokens."""

    def __init__(self, plan, full):
        self.p, self.full, self.lang = plan, full, plan["lang"]
        self.T, self.name = TEXT[plan["lang"]], plan_name(plan)

    def n(self, x):
        return num(x, self.lang)

    def tx(self, text):
        """Escaped text; dates are isolated, or right-to-left text shows them backwards."""
        t = html.escape(text)
        return re.sub(r"\d{4}-\d{2}-\d{2}", "\u2066\\g<0>\u2069", t) if self.lang == "fa" else t

    def fold(self, nodes, pid, key, side=None):
        if not nodes or not self.full:
            return ""
        rows = "".join(self.row(x, pid, side) for x in nodes)
        return (f'<details class="fold" data-d="f{html.escape(key)}"><summary>'
                f'{self.T["folded"].format(self.n(len(nodes)))}</summary><ul>{rows}</ul></details>')

    def items(self, nodes, pid, side=None):
        """Open rows first in reading order; finished ones folded under them."""
        opened = "".join(self.row(x, pid, side) for x in nodes if not all_done(x))
        done = [x for x in nodes if all_done(x)]
        return (f"<ul>{opened}</ul>" if opened else "") + self.fold(done, pid, f"{pid}{side or ''}", side)

    def notes(self, notes):
        """The plain bullets under an item, with their own indentation."""
        base = min((d for d, _ in notes), default=0)
        return "".join(f'<p style="margin-inline-start:{(d - base) * 7 + 10}px">{self.tx(plain(t))}</p>' for d, t in notes)

    def row(self, node, pid, side=None, step=False):
        e, T, st = html.escape, self.T, node["status"]
        new = new_step(node["text"])[1]
        no, text = headline(node["text"])
        iid = no or pid
        head, rest = split_text(text)
        attr, notes = "", node["notes"]
        if not node["children"] and st != "done":
            ref = (T["item" if no else "under"].format(self.n(iid)) if side is None
                   else T["side_item"].format(self.n(side)) if side else T["side_loose"])
            attr = f' data-r="{e(ref)}" data-k="{st if st in ("wait", "act") else "go"}"'
            if step:  # the card's title already says it: show the rest, keep the title for the message
                attr += f' data-t="{e(head)}"'
                head, rest = split_text(rest) if rest else (T["pill"][st], "")
                no, notes = None, []
        key = e(f"{iid}|{head[:40]}")
        if self.full:
            state = st + node["text"] + repr(node["notes"])
            attr += f' data-key="{key}" data-v="{zlib.crc32(state.encode()):x}"'
        elif len(rest) > 180:
            rest = rest[:180].rsplit(" ", 1)[0] + "…"
        label = (f'<span class="no">{self.n(no)}</span>' if no else "") + f'<span class="h">{self.tx(head)}</span>'
        if side is not None:
            label += f'<span class="nw">{T["side"]}</span>'
        if new is not None:
            label += f'<span class="nw" title="{e(T["new_tip"].format(new).strip())}">{T["new"]}</span>'
        needs = open_needs(node, self.p) if attr and st != "done" and not node["children"] else []
        if needs:
            what = self.n("، ".join(needs) if self.lang == "fa" else ", ".join(needs))
            label += f'<span class="nw hold" title="{e(T["needs_tip"].format(what))}">{T["needs"].format(what)}</span>'
        body = f"<p>{self.tx(rest)}</p>" if rest else ""
        if notes:
            body += self.notes(notes) if self.full else f'<p>{T["more"].format(self.n(len(notes)))}</p>'
        if body:
            hook = f' data-d="{key}"' if self.full else ""
            label = f"<details{hook}><summary>{label}</summary>{body}</details>"
        kids = ""
        if node["children"]:
            kids = ("<ul>" + "".join(self.row(x, iid, side) for x in node["children"]) + "</ul>"
                    if all_done(node) and self.full else self.items(node["children"], iid, side))
        return (f'<li class="{st}"{attr}><i class="ti ti-{ICON[st]}" role="img" aria-label="{T["pill"][st]}"></i>'
                f'<div class="b">{label}{kids}</div></li>')

    def card(self, title, body, st=None, c=None):
        if st == "done":  # a finished step is one line
            line = f'{html.escape(title)}<span class="pill">{self.T["pill"][st]}</span>'
            if not body:
                return f'<div class="card done"><div class="ttl">{line}</div></div>'
            return f'<details class="card done" data-d="c{html.escape(title)}"><summary class="ttl">{line}</summary>{body}</details>'
        pill = bar = ""
        if st:
            pill = f'<span class="pill">{self.T["pill"][st]}</span>'
            bar = (f'<div class="pb"><i style="width:{c["pct"]}%"></i></div>'
                   f'<div class="k">{self.T["of"].format(self.n(c["done"]), self.n(c["total"]))}</div>')
        return f'<div class="card {st or ""}"><div class="ttl">{html.escape(title)}{pill}</div>{bar}{body}</div>'

    def ring(self, pct, size=76):
        circ = 2 * 3.14159 * 27
        return (f'<svg width="{size}" height="{size}" viewBox="0 0 64 64" role="img" aria-label="{self.T["progress"]} '
                f'{self.n(pct)}{self.T["pct"]}"><circle cx="32" cy="32" r="27" fill="none" stroke="var(--bg-neutral)" stroke-width="6"/>'
                f'<circle cx="32" cy="32" r="27" fill="none" stroke="var(--done)" stroke-width="6" stroke-linecap="round" '
                f'stroke-dasharray="{circ * pct / 100:.1f} {circ:.1f}" transform="rotate(-90 32 32)"/>'
                f'<text x="32" y="37" text-anchor="middle" style="font-size:14px;font-weight:500;fill:var(--text-primary)">'
                f'{self.n(pct)}{self.T["pct"]}</text></svg>')

    def waiting(self, link=True):
        """One header line, not a list: each item appears once, in its own card."""
        found = [x["status"] for x in leaves(self.p["main"] + self.p["side"])]
        parts = []
        for k in ("wait", "act"):
            if k in found:
                body = f'<i class="ti ti-{ICON[k]}" aria-hidden="true"></i> {self.T[k].format(self.n(found.count(k)))}'
                parts.append(f'<button type="button" class="jump {k}" data-to="{k}">{body}</button>' if link and self.full
                             else f'<span class="{k}">{body}</span>')
        return f'<div class="wl">{self.T["waiting"]} {" · ".join(parts)}</div>' if parts else ""

    def facts(self):
        c, added = count(self.p["main"]), count_new(self.p["main"])
        bits = [self.T["of"].format(self.n(c["done"]), self.n(c["total"]))]
        if added:
            bits.append(self.T["added"].format(self.n(added)))
        if self.p["updated"]:
            bits.append(self.T["updated"].format(short_date(self.p["updated"])))
        if self.p["closed"]:
            bits.append(self.T["closed"])
        return self.tx(" · ".join(bits))

    def now(self):
        t = short_now(self.p["now"])
        return f'<div class="now"><i class="ti ti-map-pin" aria-hidden="true"></i> {html.escape(t)}</div>' if t else ""

    def messages(self):
        """The page gets every kind, because a new one can appear while it is open; the widget only those it shows."""
        name = self.T["plan"].format(self.name) + (f' ({self.p["file"]})' if self.p["file"] else "")
        return {"p": name, **{k: v for k, v in self.T["msg"].items() if self.full or k in self.kinds()}}

    def kinds(self):
        return {x["status"] if x["status"] in ("wait", "act") else "go"
                for x in leaves(self.p["main"] + self.p["side"]) if x["status"] != "done"}

    def legend(self):
        L, kinds = self.T["legend"], self.kinds()
        icon = {"go": ("external-link", "--acc"), "wait": ("scale", "--dec"), "act": ("checks", "--act")}
        spans = [f'<span style="--c:var({c})"><i class="ti ti-{i}" aria-hidden="true"></i> {L[k]}</span>'
                 for k, (i, c) in icon.items() if k in kinds]
        if not spans:
            return ""
        return f'<div class="lg"><span><i class="ti ti-message-2" aria-hidden="true"></i> {L["here"]}</span>{"".join(spans)}</div>'

    def render(self, commits=(), problems=()):
        e, p, T = html.escape, self.p, self.T
        by_step, loose = {}, []
        for b in p["side"]:
            o = origin_step(b["text"])
            (by_step.setdefault(o.split(".")[0], []) if o else loose).append(b)
        cards = []
        for s in p["main"]:
            c, no = count([s]), item_no(s["text"]) or ""
            st = step_state(s, c)
            if not s["children"]:
                body = f"<ul>{self.row(s, no, step=True)}</ul>" if st != "done" else ""
            elif st == "done" and self.full:
                body = "<ul>" + "".join(self.row(x, no) for x in s["children"]) + "</ul>"
            else:
                body = self.items(s["children"], no)
            rest = SOURCE.findall(plain(s["text"].split(" — ")[0]))  # what the title leaves out
            if s["children"] or st == "done":
                rest += s["text"].split(" — ", 1)[1:]
            own = [[0, x] for x in rest] + s["notes"]
            if own and self.full:
                body += (f'<details class="fold" data-d="n{html.escape(no)}"><summary>{self.T["notes"].format(self.n(len(own)))}'
                         f"</summary>{self.notes(own)}</details>")
            for b in by_step.pop(no, []):
                body += self.items([b], no, origin_step(b["text"]))
            cards.append(self.card(step_title(s["text"]), body, st, c))
        loose += [b for bs in by_step.values() for b in bs]
        if loose:
            body = self.items(loose, "", "")
            if body:
                cards.append(self.card(T["side_title"], body))
        goal = f'<div class="goal">{e(plain(p["goal"]))}</div>' if self.full and p["goal"] else ""
        tag = "h1" if self.full else "div"
        extra = ""
        if p["wait"] and self.full:
            rows = "".join(f"<li>{self.tx(plain(w))}</li>" for w in p["wait"])
            extra += (f'<details class="extra" data-d="oldwait"><summary>{T["old_wait"].format(self.n(len(p["wait"])))}'
                      f"</summary><ul>{rows}</ul></details>")
        if commits:
            rows = "".join(f"<li><code>{e(h)}</code> {e(d)} · <bdi>{e(t)}</bdi></li>" for h, d, t in commits[:30])
            extra += (f'<details class="extra" data-d="commits"><summary>{T["commits"].format(self.n(min(len(commits), 30)) + ("+" if len(commits) > 30 else ""))}'
                      f"</summary><ul>{rows}</ul></details>")
        if problems:
            rows = "".join(f'<li dir="ltr">{f"line {ln}: " if ln else ""}{e(m)}</li>' for _, ln, m in problems)
            extra += (f'<details class="extra" data-d="problems"><summary>{T["problems"].format(self.n(len(problems)))}'
                      f"</summary><ul>{rows}</ul></details>")
        return (f'<div class="pp" dir="{T["dir"]}"><div class="hd">{self.ring(count(p["main"])["pct"])}'
                f'<div style="min-width:0"><{tag} class="v">{e(plain(p["title"]))}</{tag}>{goal}'
                f'<div class="k">{self.facts()}</div>{self.now()}{self.waiting()}</div></div>'
                f'{"".join(cards)}{self.legend()}<div class="extras">{extra}</div></div>')


def as_js(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")


def render_widget(plan):
    """HTML fragment for show_widget: the host gives the colours, the icons and sendPrompt."""
    c = Cards(plan, full=False)
    return (f"<style>{small(asset('cards.css'))}</style>\n{c.render()}\n"
            f"<script>{small(asset('actions.js'))}\nmasirActions(document.querySelector('.pp'),{as_js(c.messages())})</script>")


PAGE_TEXT = {
    "fa": {"copied": "پیام کپی شد؛ در گفتگو با Claude بچسبانید و بفرستید", "changed": "پلن تازه شد: {n} مورد تغییر کرد",
           "refreshed": "پلن تازه شد", "checked": "زنده · آخرین بررسی", "offline": "ارتباط با سرور محلی قطع است",
           "gone": "فایل این پلن دیگر نیست", "unreadable": "فایل الان خوانده نشد؛ نمای قبلی مانده است",
           "manual": "کپی خودکار نشد. این متن را کپی کنید و در گفتگو با Claude بچسبانید:", "close": "بستن",
           "all": "همهٔ پلن‌ها", "plans": "پلن‌ها", "none": "هیچ پلنی پیدا نشد"},
    "en": {"copied": "Message copied. Paste it into your conversation with Claude", "changed": "Plan updated, items changed: {n}",
           "refreshed": "Plan updated", "checked": "Live · last check", "offline": "Lost the connection to the local server",
           "gone": "This plan file is gone", "unreadable": "The file could not be read just now; showing the last good view",
           "manual": "Automatic copy did not work. Copy this text and paste it into your conversation with Claude:", "close": "Close",
           "all": "All plans", "plans": "Plans", "none": "No plans found"},
}


def render_page(title, body, lang, bar="", messages=None, url="", stamp="", live=False):
    """A complete page; with live=True it follows its file through plan_server.py."""
    e, P, T = html.escape, PAGE_TEXT[lang], TEXT[lang]
    config = as_js({"url": url, "stamp": stamp, "live": live, "messages": messages, "text": P, "locale": T["locale"]})
    status = '<span class="live" id="live"><span class="dot"></span><span id="state"></span></span>' if live else ""
    top = f'<div class="bar">{bar}{status}</div>' if bar or status else ""
    return f"""<!DOCTYPE html>
<html lang="{lang}" dir="{T["dir"]}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(plain(title))}</title><link rel="icon" href="data:,"><style>{asset("cards.css")}{asset("page.css")}</style></head>
<body><main>{top}<div id="root">{body}</div></main>
<div id="toast" role="status" aria-live="polite"></div>
<dialog id="manual"><form method="dialog"><label for="manualText">{P["manual"]}</label><textarea id="manualText" readonly></textarea><button>{P["close"]}</button></form></dialog>
<script>window.MASIR={config};</script><script>{asset("actions.js")}{asset("page.js")}</script></body></html>"""


def render_html(plan):
    c = Cards(plan, full=True)
    return render_page(plan["title"], c.render(), plan["lang"], messages=c.messages())


# ---------- command line ----------

def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("plan")
    ap.add_argument("--check", action="store_true", help="list problems in the file; exit code 1 if the numbers are wrong")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--html", help="write a self-contained card page to this file")
    ap.add_argument("--widget", help="write the chat-widget fragment (show_widget) to this file")
    a = ap.parse_args()
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    try:
        plan = parse(a.plan)
    except (OSError, UnicodeDecodeError) as ex:
        print(f"Cannot read the plan: {ex}", file=sys.stderr)
        return 1
    problems = check(plan)
    if a.check:
        for level, line, msg in problems:
            print(f"{level}: {f'line {line}: ' if line else ''}{msg}")
        if not problems:
            print("ok: no problems found")
        return 1 if any(p[0] == "error" for p in problems) else 0
    if not plan["main"]:
        print("No items found under the main plan heading (## پلن اصلی / ## Main plan).", file=sys.stderr)
        return 1
    for path, render in ((a.html, render_html), (a.widget, render_widget)):
        if path:
            with open(path, "w", encoding="utf-8") as f:
                f.write(render(plan))
    s = summary(plan)
    if a.json:
        print(json.dumps(s, ensure_ascii=False, indent=2))
        return 0
    m = s["main"]
    print(f'{s["title"]}: {m["done"]}/{m["total"]} done ({m["pct"]}%), {m["doing"]} in progress, '
          f'{m["wait"]} waiting for an owner decision, {m["act"]} waiting for an owner action, {m["todo"]} not started')
    for st in s["steps"]:
        print(f'  {st["done"]}/{st["total"]}  {st["step"]}')
    if plan["side"]:
        print(f'  side branches (old form): {s["side"]["done"]}/{s["side"]["total"]} done')
    if problems:
        print(f"  {len(problems)} problem(s) in the file: run with --check")
    for path in (a.html, a.widget):
        if path:
            print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
