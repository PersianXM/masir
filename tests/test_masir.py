"""Offline tests: python tests/test_masir.py  (standard library only)."""
import html
import http.client
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
import plan_progress as pp  # noqa: E402
import plan_server as ps  # noqa: E402

EN = """# Plan: Checkout flow

Last updated: 2026-12-12

**Goal (fixed):** Pay in under a minute.

## Where we are
The form works. Details follow.

## Main plan
- [x] **1. Cart**
  - [x] 1.1 Cart page (v1.0)
- [~] **2. Payment**
  - [x] 2.1 Fields <b>and</b> validation (v1.2)
  - [ ] 2.2 Saved cards
  - [?] 2.3 Your decision: retry once, or never — 3 of 40 passed (new step from 2.1, 2026-12-12)
  - [!] 2.4 Your action: make one real payment — see the log
- [ ] **3. Receipts** — after 2.4
"""
FA = """# پلن: نمونه
آخرین به‌روزرسانی: 2026-12-10 (۱۹ آذر ۱۴۰۵)

**هدف نهایی (ثابت):** یک جمله

## الان کجاییم
منتظر یک تصمیم شما.

## پلن اصلی
- [~] **۱. مرحله**
  - [x] ۱.۱ انجام شد (2026-12-01)
  - [?] ۱.۲ تصمیم شما: این یا آن — دلیل (گام تازه از ۱.۱، 2026-12-09)
"""
MESSY = """# Plan: Messy

Last updated: 2026-12-12
**Goal:** Lose nothing.

## Where we are
Step 3: waiting for you. More.

## Main plan
Intro text nobody owns.

### Phase one
1. [x] Numbered step
   - [ ] 1.1 Child of a numbered step
     wrapped tail of it
     - plain evidence bullet
       - deeper evidence
         and its wrapped tail
     * star bullet
   - [done] 1.2 Unknown mark
+ [ ] 2. Plus marker
	- [ ] 2.1 Tab child
	- [?] 2.2 Your decision: a or b, depends on 1.1 - see it
  - Note of the whole step
<!-- - [ ] 9. hidden item -->
~~~
- [ ] 8. item inside a fence
~~~

- [ ] 3. Later
| a | table |
"""
EDGE = next((p for p in (shutil.which("msedge"), shutil.which("google-chrome"), shutil.which("chromium"),
                         r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
                         r"C:\Program Files\Google\Chrome\Application\chrome.exe") if p and os.path.exists(p)), None)


def messages(text):
    return [m for _, _, m in pp.check(pp.parse_text(text))]


def words(text):
    return re.findall(r"\w+", pp.norm(re.sub("[\u2066\u2069]", "", text)))


def lost_lines(text):
    """Lines of the main plan that are neither on the page nor in the problems: must always be empty."""
    plan = pp.parse_text(text)
    body = pp.Cards(plan, full=True).render()
    body = body + " " + " ".join(re.findall(r'(?:title|data-t)="([^"]*)"', body))
    seen = set(words(html.unescape(re.sub(r"<[^>]+>", " ", body))))
    told = {ln for _, ln, _ in pp.check(plan)}
    lost, sec, skip = [], None, False
    for no, line in enumerate(text.splitlines(), 1):
        if line.startswith("## "):
            sec = pp.section_of(line[3:])
        elif sec == "main" and line.strip().startswith(("~~~", "```")):
            skip = not skip
        elif sec == "main" and not skip and not line.startswith("<!--") and no not in told:
            missing = [w for w in words(re.sub(r"\[.\]", "", line)) if w not in seen and w not in ("new", "step", "گام", "تازه")]
            if missing:
                lost.append((no, missing))
    return lost


class NothingIsLost(unittest.TestCase):
    def test_every_line_is_shown_or_reported(self):
        for text in (EN, FA, MESSY):
            self.assertEqual(lost_lines(text), [])

    def test_your_own_plans(self):
        """MASIR_PLANS=<folder> runs the same rule on real plans."""
        folder = os.environ.get("MASIR_PLANS")
        if not folder:
            self.skipTest("MASIR_PLANS is not set")
        for f in sorted(os.listdir(folder)):
            if f.endswith(".md"):
                with self.subTest(f), open(os.path.join(folder, f), encoding="utf-8-sig") as h:
                    self.assertEqual(lost_lines(h.read()), [])

    def test_messy_structure(self):
        p = pp.parse_text(MESSY)
        self.assertEqual([pp.item_no(n["text"]) for n in pp.walk(p["main"])], ["1", "1.1", "2", "2.1", "2.2", "3"])
        self.assertEqual([t for _, t in p["main"][0]["children"][0]["notes"]],
                         ["plain evidence bullet", "deeper evidence and its wrapped tail", "star bullet"])
        self.assertEqual(p["main"][1]["notes"][0][1], "Note of the whole step")
        levels = {(lv, ln) for lv, ln, _ in p["problems"]}
        self.assertEqual({lv for lv, _ in levels}, {"error", "warn"})
        self.assertIn("unknown mark: - [done] 1.2", " ".join(m for lv, _, m in p["problems"] if lv == "error"))

    def test_owner_section_is_shown_and_reported(self):
        text = FA + "\n## منتظر مالک\n- سفارش اضافه را لغو کنید\n"
        self.assertIn("سفارش اضافه را لغو کنید", pp.render_html(pp.parse_text(text)))
        self.assertIn("goes stale", messages(text)[0])


class Reading(unittest.TestCase):
    def test_english(self):
        p = pp.parse_text(EN)
        self.assertEqual((p["lang"], p["goal"], p["updated"]), ("en", "Pay in under a minute.", "2026-12-12"))
        c = pp.count(p["main"])
        self.assertEqual((c["done"], c["total"], c["wait"], c["act"], c["todo"]), (2, 6, 1, 1, 2))
        self.assertEqual(pp.count_new(p["main"]), 1)
        self.assertEqual(messages(EN), [])

    def test_persian(self):
        p = pp.parse_text(FA)
        self.assertEqual((p["lang"], p["goal"]), ("fa", "یک جمله"))
        self.assertEqual(pp.count(p["main"])["pct"], 50)
        self.assertEqual(messages(FA), [])

    def test_wrapped_line_stays_with_its_item(self):
        p = pp.parse_text("## Main plan\n- [ ] 1. First half\n  second half\n\nother text\n")
        self.assertEqual(p["main"][0]["text"], "1. First half second half")

    def test_not_100_while_open(self):
        rows = "".join(f"- [x] {i}. a (v1)\n" for i in range(1, 300)) + "- [ ] 300. b\n"
        self.assertEqual(pp.count(pp.parse_text("## Main plan\n" + rows)["main"])["pct"], 99)

    def test_closed_plan(self):
        for line, closed in (("وضعیت: بسته", True), ("**وضعیت:** بسته (2026-12-20)", True), ("Status: closed", True),
                             ("وضعیت: وابسته به تصمیم مالک", False), ("وضعیت: هنوز بسته نشده", False), ("**Status:** not closed yet", False)):
            self.assertEqual(pp.parse_text("# x\n" + line + "\n## Main plan\n- [ ] 1. a\n")["closed"], closed, line)
        self.assertFalse(pp.parse_text(EN + "  - Status: closed\n")["closed"])

    def test_where_we_are_keeps_a_colon(self):
        self.assertEqual(pp.short_now(pp.parse_text(MESSY)["now"]), "Step 3: waiting for you")

    def test_bom_crlf(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "a.md")
            with open(path, "wb") as f:
                f.write(b"\xef\xbb\xbf" + EN.replace("\n", "\r\n").encode())
            p = pp.parse(path)
            self.assertEqual((p["title"], p["file"], pp.count(p["main"])["total"]), ("Plan: Checkout flow", "a.md", 6))

    def test_what_an_item_waits_for(self):
        p = pp.parse_text(EN)
        self.assertEqual(pp.open_needs(p["main"][2], p), ["2.4"])
        self.assertEqual(pp.open_needs(p["main"][2], pp.parse_text(EN.replace("[!] 2.4", "[x] 2.4"))), [])

    def test_long_items_get_a_short_headline(self):
        head, rest = pp.split_text("Build the sender (v2.16.0; tested). " + "detail " * 60)
        self.assertEqual(head, "Build the sender (v2.16.0; tested)")
        self.assertTrue(rest.startswith("detail"))
        head, rest = pp.split_text("word " * 60)
        self.assertLessEqual(len(head), 111)
        self.assertEqual((head[:-1] + " " + rest[1:]).split(), ["word"] * 60)  # nothing lost, nothing twice
        self.assertEqual(pp.split_text("Choose the floor for a weak clock (" + "a, " * 60 + "z)")[0], "Choose the floor for a weak clock…")


class Checking(unittest.TestCase):
    def test_uncounted_item_is_an_error(self):
        found = pp.check(pp.parse_text(EN.replace("- [ ] 2.2", "- [v] 2.2")))
        self.assertEqual([(lv, ln) for lv, ln, _ in found], [("error", 15)])

    def test_link_is_not_an_item(self):
        self.assertEqual(messages(EN + "  - [a](b.md)\n"), [])  # a note of step 3

    def test_open_code_block(self):
        self.assertIn("code block is never closed", messages("## Main plan\n- [ ] 1. a\n```\n")[0])

    def test_warnings(self):
        for old, new, expect in (
            ("2.1 Fields <b>and</b> validation (v1.2)", "2.1 Fields", "without evidence"),
            ("Your decision: retry", "Number 2: retry", "should start with"),
            ("Your action: make", "make", "should start with"),
            ("- [ ] 2.2", "- [ ] 2.1", "already used"),
            ("- [~] **2.", "- [x] **2.", "ticked but 3 item(s)"),
            ("- [x] **1.", "- [~] **1.", "not ticked"),
            ("Last updated: 2026-12-12", "", "no date"),
            ("## Main plan", "```mermaid\nclass M1,M2 done\n```\n## Main plan", "draws step 2"),
        ):
            with self.subTest(expect):
                found = messages(EN.replace(old, new))
                self.assertEqual(len(found), 1, found)
                self.assertIn(expect, found[0])


class Views(unittest.TestCase):
    def test_widget_shows_open_work_once(self):
        w = pp.render_widget(pp.parse_text(EN))
        self.assertEqual(w.count("retry once, or never"), 1)
        self.assertNotIn("Cart page", w)
        self.assertEqual(w.count("data-r="), 4)
        self.assertLess(len(w), 8500)

    def test_page_is_complete_and_escaped(self):
        h = pp.render_html(pp.parse_text(EN))
        for x in ("Cart page", "Pay in under a minute", 'dir="ltr"', "&lt;b&gt;and"):
            self.assertIn(x, h)
        self.assertNotIn("<b>and", h)
        self.assertNotRegex(h, r'(src|href)="https?:')  # nothing is loaded from the network

    def test_every_field_is_escaped(self):
        bad = "<img src=x>"
        text = EN.replace("Checkout flow", bad).replace("Pay in", bad).replace("The form", bad).replace("Cart page", bad) \
            .replace("**3. Receipts** — after", f"**3. {bad}** — {bad} after").replace("(new step from", f"(new step {bad} from") \
            + f"  - note {bad}\n\n## Waiting for the owner\n- {bad}\n"
        p = pp.parse_text(text)
        out = pp.Cards(p, True).render([("abc", "2026-12-12", bad)], [("warn", 1, bad)]) + pp.render_html(p) + pp.render_widget(p)
        self.assertNotIn("<img", out)

    def test_command_line(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "a.md")
            def run(text, *args):
                with open(path, "w", encoding="utf-8") as f:
                    f.write(text)
                return subprocess.run([sys.executable, pp.__file__, path, *args], capture_output=True).returncode
            self.assertEqual(run(EN, "--check"), 0)
            self.assertEqual(run(EN.replace("[ ] 2.2", "[v] 2.2"), "--check"), 1)
            self.assertEqual(run(EN, "--widget", path + ".w", "--html", path + ".h"), 0)
            self.assertTrue(os.path.getsize(path + ".w") and os.path.getsize(path + ".h"))
            self.assertEqual(run("# empty\n"), 1)

    def test_script_cannot_be_closed_by_a_title(self):
        self.assertNotIn("</script><i>", pp.render_html(pp.parse_text(EN.replace("Checkout flow", "a</script><i>"))))

    def test_old_side_section_still_shows(self):
        w = pp.render_widget(pp.parse_text(FA + "\n## شاخه‌های فرعی\n- [ ] کار جدا — از ۱.۲\n- [ ] بی‌مبدأ\n"))
        self.assertIn("مورد فرعی از ۱.۲", w)
        self.assertIn("بی‌مبدأ", w)


@unittest.skipUnless(EDGE, "no Edge or Chrome found")
class InTheBrowser(unittest.TestCase):
    """Runs the real page script; the page's own check starts the change it must react to."""

    def dom(self, url):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
            r = subprocess.run([EDGE, "--headless=new", "--disable-gpu", "--no-first-run", "--user-data-dir=" + profile,
                                "--virtual-time-budget=9000", "--dump-dom", url], capture_output=True, timeout=90)
        return r.stdout.decode("utf-8", "replace")

    def test_buttons_send_the_right_message(self):
        with tempfile.TemporaryDirectory() as d:
            for name, body in (("page", pp.render_html(pp.parse_text(EN))),
                               ("widget", "<meta charset=utf-8><script>function sendPrompt(){}</script>" + pp.render_widget(pp.parse_text(EN)))):
                path = os.path.join(d, name + ".html")
                with open(path, "w", encoding="utf-8") as f:
                    f.write(body + "<script>var got=[];window.sendPrompt=function(t){got.push(t)};"
                            "document.querySelectorAll('.ib').forEach(function(b){b.click()});"
                            "var o=document.createElement('pre');o.id='got';o.textContent=got.join('\\n');document.body.append(o)</script>")
                out = html.unescape(re.search(r'<pre id="got">(.*?)</pre>', self.dom("file:///" + path.replace("\\", "/")), re.S).group(1)).splitlines()
                self.assertEqual(len(out), 8, name)
                self.assertEqual(out[0], "Plan Checkout flow — item 2.2: continue here: Saved cards")
                self.assertEqual(out[3], "Plan Checkout flow — item 2.3: let's decide in a new session: Your decision: retry once, or never")
                self.assertEqual(out[7], "Plan Checkout flow — item 3: continue in a new session: Receipts")

    def follow(self, first, then):
        """The page opens on `first`; the file becomes `then` at its first check."""
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "shop.md")
            with open(path, "w", encoding="utf-8") as f:
                f.write(first)
            class Plans(ps.Plans):
                asked = frags = 0
                def stamp(self, *names):
                    self.asked += 1
                    if self.asked == 2 and then:
                        with open(path, "w", encoding="utf-8") as f:
                            f.write(then)
                    return super().stamp(*names)
                def one(self, name):
                    self.frags += 1
                    return super().one(name)
            plans = Plans(d)
            srv = ps.Server(("127.0.0.1", 0), ps.make_handler(plans))
            threading.Thread(target=srv.serve_forever, daemon=True).start()
            try:
                return self.dom(f"http://localhost:{srv.server_address[1]}/p/shop"), plans
            finally:
                srv.shutdown()
                srv.server_close()

    def test_a_new_kind_of_item_appears_while_the_page_is_open(self):
        first = "# Plan: S\n## Main plan\n- [~] 1. A\n  - [ ] 1.1 b\n"
        out, plans = self.follow(first, first + "  - [?] 1.2 Your decision: c or d\n  - [!] 1.3 Your action: e\n")
        self.assertEqual(out.count('class="ib '), 6)
        self.assertIn("Live · last check", out)
        self.assertNotIn('class="live off"', out)
        self.assertIn("items changed: 2", out)
        self.assertEqual(plans.frags, 2)  # drawn once, not at every check

    def test_a_commit_alone_is_quiet(self):
        with mock.patch.object(ps.Plans, "commits_since", lambda self, n: [("abc", "2026-12-12", "feat: x")] if self.asked > 1 else []):
            real = ps.Plans.stamp
            with mock.patch.object(ps.Plans, "stamp", lambda self, *n: real(self, *n) + ("x" if self.asked > 1 else "")):
                out, _ = self.follow(EN, None)
        self.assertIn("feat: x", out)
        self.assertNotIn("Plan updated<", out)


class Serving(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = self.tmp.name
        self.write("shop.md", EN)
        self.write("notes.md", "# Not a plan\n")
        self.srv = ps.Server(("127.0.0.1", 0), ps.make_handler(ps.Plans(self.dir)))
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()
        self.tmp.cleanup()

    def write(self, name, text):
        with open(os.path.join(self.dir, name), "w", encoding="utf-8") as f:
            f.write(text)

    def get(self, path, host="localhost"):
        c = http.client.HTTPConnection("127.0.0.1", self.srv.server_address[1], timeout=10)
        c.request("GET", path, headers={"Host": host})
        r = c.getresponse()
        out = r.status, r.read().decode("utf-8")
        c.close()
        return out

    def test_pages(self):
        status, body = self.get("/")
        self.assertEqual(status, 200)
        self.assertIn('href="/p/shop"', body)
        self.assertNotIn('href="/p/notes"', body)
        self.assertEqual(self.get("/p/shop")[0], 200)
        self.assertEqual(self.get("/p/none")[0], 404)
        self.assertEqual(self.get("/p/..%2F..%2Fx")[0], 404)

    def test_only_local_names(self):
        self.assertEqual(self.get("/p/shop", host="evil.example")[0], 403)

    def test_stamp_follows_the_file_and_a_broken_file_is_reported(self):
        first = self.get("/stamp/shop")[1]
        self.write("shop.md", EN + "- [ ] 4. More\n")
        self.assertNotEqual(self.get("/stamp/shop")[1], first)
        self.assertNotIn("<html", self.get("/frag/shop")[1])
        self.write("shop.md", "")
        self.assertEqual(self.get("/frag/shop")[0], 500)

    def test_port_is_not_shared(self):
        with self.assertRaises(OSError):
            ps.Server(self.srv.server_address, ps.make_handler(ps.Plans(self.dir))).server_close()

    def test_second_start_of_the_same_project(self):
        port = self.srv.server_address[1]
        self.assertEqual(ps.running_id(port), ps.folder_id(self.dir))
        with tempfile.TemporaryDirectory() as other:
            for folder, code in ((self.dir, 0), (other, 1)):
                r = subprocess.run([sys.executable, ps.__file__, folder, "--port", str(port)], capture_output=True, timeout=20)
                self.assertEqual(r.returncode, code)

    def test_commits_after_the_plan(self):
        def git(*a):
            subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *a],
                           cwd=self.dir, check=True, capture_output=True)
        git("init", "-q")
        git("add", "shop.md")
        git("commit", "-qm", "plan")
        self.write("code.py", "1")
        git("add", "code.py")
        git("commit", "-qm", "feat: work")
        git("add", "notes.md")
        git("commit", "-qm", "docs only")
        self.assertEqual([s for _, _, s in ps.Plans(self.dir).commits_since("shop")], ["feat: work"])


if __name__ == "__main__":
    unittest.main()
