"""Count progress in a docs/plans/<name>.md file and optionally render a card view.

Usage:
  python plan_progress.py PLAN.md                 # text summary
  python plan_progress.py PLAN.md --json          # numbers as JSON
  python plan_progress.py PLAN.md --html OUT.html # self-contained RTL card page
  python plan_progress.py PLAN.md --widget OUT.html # chat widget with "here" and "new session" buttons

Status marks: [x] done, [~] in progress, [ ] not started, [?] owner decision, [!] owner action.

Read-only on PLAN.md. Standard library only.
"""
import argparse
import html
import json
import re
import sys

FA_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
ITEM = re.compile(r"^(\s*)[-*]\s+\[([ xX~?!])\]\s+(.*)$")
STATUS = {"x": "done", "X": "done", "~": "doing", " ": "todo", "?": "wait", "!": "act"}

MAIN_HEADS = ("پلن اصلی", "main plan")
SIDE_HEADS = ("شاخه‌های فرعی", "شاخه های فرعی", "side branches")
NOW_HEADS = ("الان کجاییم", "where we are")
WAIT_HEADS = ("منتظر مالک", "waiting for the owner")


def norm(s):
    return s.translate(FA_DIGITS)


def section_of(title):
    t = title.strip().lower().replace("‌", "")
    for key, heads in (("main", MAIN_HEADS), ("side", SIDE_HEADS),
                       ("now", NOW_HEADS), ("wait", WAIT_HEADS)):
        if any(t.startswith(h.replace("‌", "")) for h in heads):
            return key
    return None


def clean(text):
    return re.sub(r"\*\*(.+?)\*\*", r"\1", text).strip()


def parse(path):
    with open(path, encoding="utf-8") as f:
        lines = f.read().splitlines()
    plan = {"title": "", "goal": "", "updated": "", "now": [], "wait": [],
            "main": [], "side": []}
    sec, in_code, stack = None, False, []
    for line in lines:
        if line.strip().startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            continue
        if line.startswith("# ") and not plan["title"]:
            plan["title"] = line[2:].strip()
            continue
        if line.startswith("## "):
            sec, stack = section_of(line[3:]), []
            continue
        if not plan["goal"] and ("هدف نهایی" in line or line.lower().startswith("**goal")):
            g = clean(line)
            plan["goal"] = g.split(":", 1)[-1].strip() if ":" in g else g
        if not plan["updated"] and ("آخرین به‌روزرسانی" in line or line.lower().startswith("last updated")):
            plan["updated"] = line.split(":", 1)[-1].strip()
        if sec in ("now", "wait"):
            s = line.strip()
            if s:
                plan[sec].append(clean(s.lstrip("-* ")))
            continue
        if sec not in ("main", "side"):
            continue
        m = ITEM.match(line)
        if not m:
            continue
        depth = len(m.group(1).expandtabs(2)) // 2
        node = {"status": STATUS[m.group(2)], "text": clean(m.group(3)), "children": []}
        while stack and stack[-1][0] >= depth:
            stack.pop()
        if stack:
            stack[-1][1]["children"].append(node)
        else:
            plan[sec].append(node)
        stack.append((depth, node))
    return plan


def leaves(nodes):
    for n in nodes:
        if n["children"]:
            yield from leaves(n["children"])
        else:
            yield n


def count(nodes):
    c = {"done": 0, "doing": 0, "todo": 0, "wait": 0, "act": 0}
    for n in leaves(nodes):
        c[n["status"]] += 1
    c["total"] = sum(c.values())
    c["pct"] = round(100 * c["done"] / c["total"]) if c["total"] else 0
    return c


def step_no(text):
    m = re.match(r"\s*(\d+)", norm(text))
    return m.group(1) if m else None


def origin_step(text):
    """Origin item of a side branch: '2.9' from '— از ۲.۹' (or 'کنار ۲.۸'), else None."""
    m = re.search(r"(?:—|-)\s*(?:از|from)\s*(\d+(?:\.\d+)*)", norm(text))
    if not m:
        m = re.search(r"(?:کنار|beside)\s*(\d+(?:\.\d+)*)", norm(text))
    return m.group(1) if m else None


def summary(plan):
    total = count(plan["main"])
    out = {"title": plan["title"], "goal": plan["goal"], "updated": plan["updated"],
           "main": total, "steps": [], "side": count(plan["side"]),
           "now": plan["now"], "waiting": plan["wait"]}
    for s in plan["main"]:
        out["steps"].append({"step": s["text"], "status": s["status"], **count([s])})
    return out


FA = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")


def fa(n):
    return str(n).translate(FA)


ICON = {"done": "✓", "doing": "◐", "todo": "○", "wait": "?", "act": "!"}
PILL = {"done": "کامل", "doing": "در حال کار", "todo": "مانده", "wait": "منتظر تصمیم شما", "act": "منتظر اقدام شما"}


def step_state(step, c):
    if c["total"] and c["done"] == c["total"]:
        return "done"
    if step["status"] in ("wait", "act"):
        return step["status"]
    if c["done"] or c["doing"] or step["status"] == "doing":
        return "doing"
    return "todo"


NEW_TAG = re.compile(r"\s*\((?:گام تازه|new step)([^()]*)\)")


def new_step(text):
    """('text without the tag', 'from 2.9, 2026-12-12') for a step found on the way, else (text, None)."""
    m = NEW_TAG.search(text)
    if not m:
        return text, None
    return (text[:m.start()] + text[m.end():]).strip(), m.group(1).strip(" ،,")


def count_new(nodes):
    n = 0
    for x in nodes:
        n += 1 if new_step(x["text"])[1] is not None else 0
        n += count_new(x["children"])
    return n


def sub_li(n, depth=0):
    e = html.escape
    txt, nw = new_step(n["text"])
    badge = f' <span class="nw" title="{e(nw)}">تازه</span>' if nw is not None else ""
    out = f'<li class="s-{n["status"]}" style="margin-right:{depth*16}px"><b>{ICON[n["status"]]}</b>{e(txt)}{badge}</li>'
    for ch in n["children"]:
        out += sub_li(ch, depth + 1)
    return out


def render_html(plan):
    e = html.escape
    tot = count(plan["main"])
    k = count_new(plan["main"])
    new_line = f" · {fa(k)} گام در حین کار اضافه شد" if k else ""
    by_step = {}
    loose = []
    for b in plan["side"]:
        o = origin_step(b["text"])
        (by_step.setdefault(o.split(".")[0], []) if o else loose).append(b)
    circ = 2 * 3.14159 * 27
    cards = []
    for s in plan["main"]:
        c = count([s])
        st = step_state(s, c)
        subs = "".join(sub_li(ch) for ch in s["children"])
        no = step_no(s["text"])
        br = by_step.get(no, []) if no else []
        brs = "".join(f'<span class="b-{b["status"]}">{e(b["text"])}</span>' for b in br)
        cards.append(
            f'<div class="st"><div class="dot d-{st}">{ICON[st]}</div><div class="card c-{st}">'
            f'<div class="ttl">{e(s["text"].split(" — ")[0])}<span class="pill p-{st}">{PILL[st]}</span></div>'
            f'<div class="pb"><i style="width:{c["pct"]}%"></i></div>'
            f'<div class="meta">{fa(c["done"])} از {fa(c["total"])} انجام</div>'
            + (f'<ul class="sub">{subs}</ul>' if subs else "")
            + (f'<div class="br">شاخهٔ فرعی: {brs}</div>' if brs else "")
            + "</div></div>")
    loose_html = ""
    if loose:
        loose_html = ('<div class="card loose"><div class="ttl">شاخه‌های فرعی دیگر</div><ul class="sub">'
                      + "".join(sub_li(b) for b in loose) + "</ul></div>")
    wait_html = ""
    if plan["wait"]:
        wait_html = ('<div class="card c-wait"><div class="ttl">منتظر شما</div><ul class="sub">'
                     + "".join(f"<li><b>?</b>{e(w)}</li>" for w in plan["wait"]) + "</ul></div>")
    now = e(" ".join(plan["now"][:1])) if plan["now"] else ""
    return f"""<!DOCTYPE html>
<html lang="fa" dir="rtl"><head><meta charset="utf-8"><title>{e(plan["title"])}</title>
<style>
:root{{--bg:#FAF9F5;--card:#fff;--tx:#1F1E1D;--mut:#6B6A65;--ln:#E2E0D8;
--ok:#6B7F4E;--okbg:#ECEFE4;--go:#C27C3E;--gobg:#F8EADC;--w:#B5453A;--wbg:#F6E2DF;--a:#A0553A;--abg:#F3E3DB;--ac:#D97757;--acbg:#FAE6DE}}
@media (prefers-color-scheme:dark){{:root{{--bg:#1F1E1D;--card:#2A2927;--tx:#F1EFE8;--mut:#B4B2A9;--ln:#444441;
--ok:#A3B57E;--okbg:#343C28;--go:#E0A46A;--gobg:#4A3523;--w:#E58B80;--wbg:#4C2723;--a:#DB9A78;--abg:#472C21;--ac:#E8957A;--acbg:#4D2E24}}}}
body{{margin:0;background:var(--bg);color:var(--tx);font:15px/1.7 Vazirmatn,"Segoe UI",Tahoma,sans-serif}}
.wrap{{max-width:760px;margin:32px auto;padding:0 20px}}
.hd{{display:flex;align-items:center;gap:20px;margin-bottom:24px}}
.hd h1{{font-size:20px;font-weight:600;margin:0}}.k{{font-size:13px;color:var(--mut)}}
.now{{margin-right:auto;padding:6px 12px;border-radius:8px;background:var(--gobg);color:var(--go);font-size:13px;max-width:260px}}
.tl{{position:relative;padding-right:34px}}.tl:before{{content:"";position:absolute;right:12px;top:10px;bottom:10px;border-right:2px solid var(--ln)}}
.st{{position:relative;margin-bottom:16px}}
.dot{{position:absolute;right:-34px;top:12px;width:24px;height:24px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:13px;background:var(--card);border:2px solid var(--ln);color:var(--mut)}}
.d-done{{background:var(--ok);border-color:var(--ok);color:var(--card)}}.d-doing{{border-color:var(--go);color:var(--go)}}.d-wait{{border-color:var(--w);color:var(--w)}}.d-act{{border-color:var(--a);color:var(--a)}}
.card{{background:var(--card);border:1px solid var(--ln);border-radius:12px;padding:12px 16px}}
.c-doing{{border-color:var(--go)}}.c-wait{{border-color:var(--w)}}.c-act{{border-color:var(--a)}}.loose,.c-wait{{margin-top:16px}}
.ttl{{display:flex;align-items:center;gap:8px;font-weight:600}}
.pill{{margin-right:auto;font-size:12px;font-weight:400;padding:1px 10px;border-radius:10px;white-space:nowrap}}
.p-done{{background:var(--okbg);color:var(--ok)}}.p-doing{{background:var(--gobg);color:var(--go)}}.p-wait{{background:var(--wbg);color:var(--w)}}.p-act{{background:var(--abg);color:var(--a)}}.p-todo{{background:var(--ln);color:var(--mut)}}
.pb{{height:5px;border-radius:3px;background:var(--ln);margin:10px 0 4px;overflow:hidden}}.pb i{{display:block;height:100%;background:var(--ok)}}
.meta{{font-size:12px;color:var(--mut)}}
.sub{{list-style:none;margin:8px 0 0;padding:0;font-size:14px}}.sub li{{display:flex;gap:8px;padding:2px 0;color:var(--mut)}}
.nw{{font-size:11px;padding:0 7px;border-radius:9px;background:var(--acbg);color:var(--ac)}}
.sub b{{width:16px;flex:none;text-align:center}}.s-done b{{color:var(--ok)}}.s-doing b{{color:var(--go)}}.s-wait b,.c-wait li b{{color:var(--w)}}.s-act b{{color:var(--a)}}
.br{{margin-top:10px;padding:6px 10px;border:1px dashed var(--ac);border-radius:8px;font-size:12px;color:var(--ac);display:flex;gap:6px;flex-wrap:wrap}}
.br span{{background:var(--acbg);padding:1px 8px;border-radius:10px}}.br .b-done:after{{content:" ✓"}}
.lg{{display:flex;gap:16px;flex-wrap:wrap;font-size:12px;color:var(--mut);margin-top:20px}}
</style></head><body><div class="wrap">
<div class="hd">
<svg width="72" height="72" viewBox="0 0 64 64"><circle cx="32" cy="32" r="27" fill="none" stroke="var(--ln)" stroke-width="6"/>
<circle cx="32" cy="32" r="27" fill="none" stroke="var(--ok)" stroke-width="6" stroke-linecap="round" stroke-dasharray="{circ*tot['pct']/100:.1f} {circ:.1f}" transform="rotate(-90 32 32)"/>
<text x="32" y="37" text-anchor="middle" font-size="14" font-weight="600" fill="var(--tx)">{fa(tot['pct'])}٪</text></svg>
<div><h1>{e(plan["title"])}</h1><div class="k">{e(plan["goal"])}</div>
<div class="k">{fa(tot['done'])} از {fa(tot['total'])} زیرمرحله انجام{new_line} · {e(plan["updated"])}</div></div>
{f'<div class="now">الان: {now}</div>' if now else ''}
</div>
<div class="tl">{''.join(cards)}</div>{loose_html}{wait_html}
<div class="lg"><span>✓ انجام</span><span>◐ در حال کار</span><span>? منتظر شما</span><span>○ مانده</span><span style="color:var(--ac)">┆ شاخهٔ فرعی</span></div>
</div></body></html>"""


def plain(text):
    """Text for display: no markdown code marks."""
    return text.replace("`", "")


def short_date(updated):
    """'2026-12-10 (۱۹ آذر ۱۴۰۵؛ …)، …' -> '2026-12-10 · ۱۹ آذر ۱۴۰۵'."""
    d = re.search(r"\d{4}-\d{2}-\d{2}", updated)
    j = re.search(r"\(([۰-۹]{1,2} \S+ [۰-۹]{4})", updated)
    parts = [x.group(1) if x is j else x.group(0) for x in (d, j) if x]
    return " · ".join(parts) or plain(updated)[:30]


def short_now(lines, limit=90):
    """First sentence of «الان کجاییم», plain and short."""
    if not lines:
        return ""
    t = plain(lines[0])
    m = re.search(r"[.:](\s|$)", t)
    if m:
        t = t[:m.start()]
    t = t.strip()
    return t if len(t) <= limit else t[:limit - 1].rstrip() + "…"


def step_title(text):
    """Main-step title for a card: no file paths, sources or dates in brackets."""
    t = plain(text.split(" — ")[0])
    t = re.sub(r"\s*\([^()]*(?:/|\.md|\d{4}-\d{2}-\d{2})[^()]*\)", "", t)
    return t.strip()


def item_id(text, parent_id):
    """'2.10' from '۲.۱۰ ...', else the parent's id (for unnumbered sub-items)."""
    m = re.match(r"\s*(\d+(?:\.\d+)*)", norm(text))
    return m.group(1) if m else parent_id


def plan_name(plan):
    t = plan["title"].split(":", 1)[-1].strip()
    return re.sub(r"\s*\(.*?\)\s*$", "", t) or t


def w_item(n, pid, pname, depth=0, side=None):
    """One sub-item row for the chat widget. Leaves that are not done get two buttons:
    «همین‌جا» (continue in this session) and «ادامه در جلسهٔ جدید» (start a new session)."""
    e = html.escape
    iid = item_id(n["text"], pid) if side is None else pid
    icon = {"done": "ti-circle-check c-ok", "doing": "ti-clock c-go",
            "todo": "ti-circle c-td", "wait": "ti-user-question c-w",
            "act": "ti-hand-finger c-a"}[n["status"]]
    act = ""
    if not n["children"] and n["status"] != "done":
        short = n["text"] if len(n["text"]) <= 160 else n["text"][:157] + "…"
        ref = (f"پلن {pname} — مورد {iid.translate(FA)}" if side is None
               else f"پلن {pname} — مورد فرعی{' از ' + side.translate(FA) if side else ''}")
        if n["status"] == "wait":
            new_p, here_p = (f"{ref}: تصمیم را در یک جلسهٔ جدید بگیریم: {short}",
                             f"{ref}: تصمیم را همین‌جا بگیریم: {short}")
            label, ico = "تصمیم در جلسهٔ جدید", "ti-scale"
            here_label = "تصمیم همین‌جا"
        elif n["status"] == "act":
            new_p, here_p = (f"{ref} را انجام دادم؛ در یک جلسهٔ جدید ادامه بده: {short}",
                             f"{ref} را انجام دادم؛ همین‌جا ادامه بده: {short}")
            label, ico = "انجام دادم، ادامه در جلسهٔ جدید", "ti-checks"
            here_label = "انجام دادم، ادامه همین‌جا"
        else:
            new_p, here_p = (f"{ref} را در یک جلسهٔ جدید ادامه بده: {short}",
                             f"{ref} را همین‌جا ادامه بده: {short}")
            label, ico = "ادامه در جلسهٔ جدید", "ti-external-link"
            here_label = "ادامه همین‌جا"
        kind = {"wait": " dec", "act": " own"}.get(n["status"], "")
        # icon buttons; the meaning is in title (hover tip) and aria-label (screen readers)
        act = (f'<span class="acts"><button class="ib here" data-p="{e(here_p)}" '
               f'title="{here_label}" aria-label="{here_label}" '
               f'onclick="sendPrompt(this.dataset.p)"><i class="ti ti-message-2" aria-hidden="true"></i></button>'
               f'<button class="ib go{kind}" data-p="{e(new_p)}" '
               f'title="{label}" aria-label="{label}" '
               f'onclick="sendPrompt(this.dataset.p)"><i class="ti {ico}" aria-hidden="true"></i></button></span>')
    tag = '<span class="sb">فرعی</span>' if side is not None and depth == 0 else ""
    shown, nw = new_step(n["text"])
    if nw is not None:
        tag += f'<span class="nw" title="{e("گام تازه " + nw)}">تازه</span>'
    n = {**n, "text": shown}
    out = (f'<li style="padding-right:{depth*16}px"><i class="ti {icon}" aria-hidden="true"></i>{tag}'
           f'<span class="tx">{e(plain(n["text"].split(" — ")[0] if n["status"] == "done" else n["text"]))}</span>{act}</li>')
    for ch in n["children"]:
        out += w_item(ch, iid, pname, depth + 1, side)
    return out


def render_widget(plan):
    """HTML fragment for the chat widget (show_widget): host CSS variables, sendPrompt buttons."""
    e = html.escape
    pname = plan_name(plan)
    tot = count(plan["main"])
    k = count_new(plan["main"])
    new_line = f" · {fa(k)} گام در حین کار اضافه شد" if k else ""
    by_step, loose = {}, []
    for b in plan["side"]:
        o = origin_step(b["text"])
        (by_step.setdefault(o.split(".")[0], []) if o else loose).append(b)
    circ = 2 * 3.14159 * 27
    pill = {"done": ("ok", "کامل"), "doing": ("go", "در حال کار"),
            "wait": ("w", "منتظر تصمیم شما"), "act": ("a", "منتظر اقدام شما"),
            "todo": ("td", "مانده")}
    cards = []
    for s in plan["main"]:
        c = count([s])
        st = step_state(s, c)
        no = step_no(s["text"]) or ""
        subs = "".join(w_item(ch, no, pname) for ch in s["children"])
        if not s["children"] and st != "done":
            subs = w_item(s, no, pname)
        mine = by_step.get(no, [])
        brs = "".join(f'<span>{e(plain(b["text"].split(" (")[0].split(" — ")[0]))} ✓</span>'
                      for b in mine if b["status"] == "done")
        open_br = "".join(w_item(b, no, pname, side=origin_step(b["text"])) for b in mine if b["status"] != "done")
        cls, label = pill[st]
        cards.append(
            f'<div class="card {cls}"><div class="ttl">{e(step_title(s["text"]))}'
            f'<span class="pill {cls}">{label}</span></div>'
            f'<div class="pb"><i style="width:{c["pct"]}%"></i></div>'
            f'<div class="meta">{fa(c["done"])} از {fa(c["total"])} انجام</div>'
            + (f'<ul class="sub">{subs if st != "done" else ""}{open_br}</ul>'
               if (subs and st != "done") or open_br else "")
            + (f'<div class="br"><i class="ti ti-git-branch" aria-hidden="true"></i>فرعی: {brs}</div>' if brs else "")
            + "</div>")
    loose_open = "".join(w_item(b, "", pname, side="") for b in loose if b["status"] != "done")
    if loose_open:
        cards.append('<div class="card"><div class="ttl">شاخه‌های فرعی</div>'
                     f'<ul class="sub">{loose_open}</ul></div>')
    now = e(short_now(plan["now"]))
    wait_card = ""
    groups = []
    for status, title, icon in (("wait", "تصمیم‌ها", "ti-user-question c-w"),
                                ("act", "کارهای شما", "ti-hand-finger c-a")):
        items = []
        for lf in [*leaves(plan["main"]), *leaves(plan["side"])]:
            if lf["status"] == status:
                items.append(lf)
        if items:
            rows = "".join(f'<li><i class="ti {icon}" aria-hidden="true"></i>'
                           f'<span class="tx">{e(plain(new_step(lf["text"])[0]))}</span></li>' for lf in items)
            groups.append((title, len(items), rows, " a" if status == "act" else ""))
    if groups:
        n_all = sum(g[1] for g in groups)
        body = "".join(f'<div class="grp{gc}">{t} ({fa(k)})</div><ul class="sub">{r}</ul>'
                       for t, k, r, gc in groups)
        wait_card = (f'<div class="card w"><div class="ttl">منتظر شما'
                     f'<span class="pill w">{fa(n_all)} مورد</span></div>{body}'
                     f'<div class="meta">دکمه‌های هر مورد در کارت مرحلهٔ خودش است.</div></div>')
    return f"""<h2 class="sr-only">پلن {e(pname)}: {fa(tot['done'])} از {fa(tot['total'])} انجام، با دکمهٔ ادامه برای هر کار باقی‌مانده</h2>
<style>
.pp{{direction:rtl;font-size:14px;line-height:1.6;padding:.5rem 0;--m-done:#6B7F4E;--m-doing:#C27C3E;--m-dec:#B5453A;--m-act:#A0553A;--m-acc:#D97757;--m-neu:#87867F}}
[data-mode="dark"] .pp{{--m-done:#A3B57E;--m-doing:#E0A46A;--m-dec:#E58B80;--m-act:#DB9A78;--m-acc:#E8957A;--m-neu:#A6A59E}}
@media (prefers-color-scheme:dark){{:root:not([data-mode]) .pp{{--m-done:#A3B57E;--m-doing:#E0A46A;--m-dec:#E58B80;--m-act:#DB9A78;--m-acc:#E8957A;--m-neu:#A6A59E}}}}
.pp .hd{{display:flex;align-items:center;gap:16px;margin-bottom:14px}}
.pp .k{{font-size:12px;color:var(--text-secondary)}}.pp .v{{font-size:18px;font-weight:500}}
.pp .now{{margin-top:4px;font-size:13px;color:var(--text-primary)}}
.pp .card{{border:.5px solid var(--border);border-radius:12px;padding:10px 14px;margin-bottom:10px;background:var(--surface-2)}}
.pp .card.go{{border-color:var(--m-doing)}}.pp .card.w{{border-color:var(--m-dec)}}.pp .card.a{{border-color:var(--m-act)}}
.pp .ttl{{display:flex;align-items:center;gap:8px;font-weight:500}}
.pp .pill{{margin-right:auto;font-size:11px;font-weight:400;padding:1px 8px;border-radius:10px;white-space:nowrap}}
.pp .pill.ok{{background:color-mix(in srgb,var(--m-done) 14%,transparent);color:var(--m-done)}}.pp .pill.go{{background:color-mix(in srgb,var(--m-doing) 14%,transparent);color:var(--m-doing)}}
.pp .pill.w{{background:color-mix(in srgb,var(--m-dec) 14%,transparent);color:var(--m-dec)}}.pp .pill.a{{background:color-mix(in srgb,var(--m-act) 14%,transparent);color:var(--m-act)}}.pp .pill.td{{background:var(--bg-neutral);color:var(--text-secondary)}}
.pp .pb{{height:4px;border-radius:2px;background:var(--bg-neutral);margin:8px 0 4px;overflow:hidden}}.pp .pb i{{display:block;height:100%;background:var(--m-done)}}
.pp .meta{{font-size:12px;color:var(--text-secondary)}}
.pp .sub{{list-style:none;margin:6px 0 0;padding:0;font-size:13px}}
.pp .sub li{{display:flex;gap:8px;align-items:center;padding:3px 0;color:var(--text-secondary)}}
.pp .sub .tx{{flex:1}}.pp .sub .ti{{font-size:15px;flex:none}}
.pp .c-ok{{color:var(--m-done)}}.pp .c-go{{color:var(--m-doing)}}.pp .c-w{{color:var(--m-dec)}}.pp .c-a{{color:var(--m-act)}}.pp .c-td{{color:var(--m-neu)}}
.pp .acts{{flex:none;display:flex;gap:6px}}
.pp .nw{{flex:none;font-size:11px;padding:0 7px;border-radius:9px;background:color-mix(in srgb,var(--m-acc) 14%,transparent);color:var(--m-acc)}}
.pp .sb{{flex:none;font-size:11px;padding:0 7px;border-radius:9px;border:.5px dashed var(--m-acc);color:var(--m-acc)}}
.pp button.ib{{width:30px;height:28px;padding:0;display:inline-flex;align-items:center;justify-content:center;border-radius:var(--radius);cursor:pointer}}
.pp button.ib .ti{{font-size:17px}}
.pp button.go{{border:.5px solid var(--m-acc);background:color-mix(in srgb,var(--m-acc) 14%,transparent);color:var(--m-acc)}}
.pp button.go:hover{{background:color-mix(in srgb,var(--m-acc) 26%,transparent)}}
.pp button.here{{border:.5px solid var(--border);background:transparent;color:var(--m-neu)}}
.pp button.here:hover{{border-color:var(--border-strong);color:var(--text-primary)}}
.pp .lg{{display:flex;gap:14px;flex-wrap:wrap;font-size:12px;color:var(--text-secondary);margin-top:4px}}
.pp .lg span{{display:inline-flex;align-items:center;gap:4px}}.pp .lg .ti{{font-size:15px}}
.pp .tag{{flex:none;font-size:11px;padding:1px 8px;border-radius:10px;background:color-mix(in srgb,var(--m-dec) 14%,transparent);color:var(--m-dec)}}
.pp .br{{margin-top:8px;padding:5px 10px;border:1px dashed var(--m-acc);border-radius:var(--radius);font-size:12px;color:var(--m-acc);display:flex;gap:6px;flex-wrap:wrap;align-items:center}}
.pp .br span{{background:color-mix(in srgb,var(--m-acc) 14%,transparent);padding:1px 8px;border-radius:10px}}
.pp .grp{{font-size:12px;color:var(--m-dec);margin-top:8px}}.pp .grp.a{{color:var(--m-act)}}
.pp button.go.dec{{border-color:var(--m-dec);background:color-mix(in srgb,var(--m-dec) 14%,transparent);color:var(--m-dec)}}
.pp button.go.own{{border-color:var(--m-act);background:color-mix(in srgb,var(--m-act) 14%,transparent);color:var(--m-act)}}
</style>
<div class="pp"><div class="hd">
<svg width="76" height="76" viewBox="0 0 64 64" role="img" style="flex:none"><title>پیشرفت</title><desc>{fa(tot['pct'])} درصد</desc><circle cx="32" cy="32" r="27" fill="none" stroke="var(--bg-neutral)" stroke-width="6"/><circle cx="32" cy="32" r="27" fill="none" stroke="var(--m-done)" stroke-width="6" stroke-linecap="round" stroke-dasharray="{circ*tot['pct']/100:.1f} {circ:.1f}" transform="rotate(-90 32 32)"/><text x="32" y="37" text-anchor="middle" style="font-size:14px;font-weight:500;fill:var(--text-primary)">{fa(tot['pct'])}٪</text></svg>
<div style="min-width:0"><div class="v">{e(plan["title"])}</div><div class="k">{fa(tot['done'])} از {fa(tot['total'])} انجام{new_line} · به‌روز: {e(short_date(plan["updated"]))}</div>
{f'<div class="now"><i class="ti ti-map-pin" aria-hidden="true"></i> {now}</div>' if now else ''}</div></div>
{wait_card}{''.join(cards)}
<div class="lg"><span><i class="ti ti-message-2" aria-hidden="true"></i>همین‌جا</span><span style="color:var(--m-acc)"><i class="ti ti-external-link" aria-hidden="true"></i>جلسهٔ جدید</span><span style="color:var(--m-dec)"><i class="ti ti-scale" aria-hidden="true"></i>تصمیم در جلسهٔ جدید</span><span style="color:var(--m-act)"><i class="ti ti-checks" aria-hidden="true"></i>انجام دادم، جلسهٔ جدید</span></div></div>"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("plan")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--html")
    ap.add_argument("--widget", help="write the chat-widget fragment (show_widget) to this file")
    a = ap.parse_args()
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    plan = parse(a.plan)
    if not plan["main"]:
        print("No items found under the main plan heading (## پلن اصلی / ## Main plan).", file=sys.stderr)
        return 1
    s = summary(plan)
    if a.html:
        with open(a.html, "w", encoding="utf-8") as f:
            f.write(render_html(plan))
    if a.widget:
        with open(a.widget, "w", encoding="utf-8") as f:
            f.write(render_widget(plan))
    if a.json:
        print(json.dumps(s, ensure_ascii=False, indent=2))
    else:
        m = s["main"]
        print(f'{s["title"]}: {m["done"]}/{m["total"]} done ({m["pct"]}%), '
              f'{m["doing"]} in progress, {m["wait"]} waiting for an owner decision, {m["act"]} waiting for an owner action, '
              f'{m["todo"]} not started')
        for st in s["steps"]:
            print(f'  {st["done"]}/{st["total"]}  {st["step"]}')
        sd = s["side"]
        extra = "".join(f', {sd[k]} {t}' for k, t in (("wait", "waiting for an owner decision"),
                         ("act", "waiting for an owner action")) if sd[k])
        print(f'  side branches: {sd["done"]}/{sd["total"]} done{extra}')
        if a.html:
            print(f"wrote {a.html}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
