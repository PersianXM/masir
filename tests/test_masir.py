"""Offline tests: python tests/test_masir.py  (standard library only)."""
import http.client
import os
import subprocess
import sys
import tempfile
import threading
import unittest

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

## منتظر مالک
- چیزی
"""


def messages(text):
    return [m for _, _, m in pp.check(pp.parse_text(text))]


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
        self.assertTrue(pp.parse_text(FA.replace("## الان", "وضعیت: بسته\n\n## الان"))["closed"])

    def test_long_items_get_a_short_headline(self):
        head, rest = pp.split_text("Build the sender (v2.16.0; tested). " + "detail " * 60)
        self.assertEqual(head, "Build the sender (v2.16.0; tested)")
        self.assertTrue(rest.startswith("detail"))
        head, rest = pp.split_text("word " * 60)
        self.assertLessEqual(len(head), 111)
        self.assertEqual(rest, ("word " * 60).strip())  # nothing is lost


class Checking(unittest.TestCase):
    def test_uncounted_item_is_an_error(self):
        found = pp.check(pp.parse_text(EN.replace("- [ ] 2.2", "- [v] 2.2")))
        self.assertEqual([(lv, ln) for lv, ln, _ in found], [("error", 15)])

    def test_link_is_not_an_item(self):
        self.assertEqual(messages(EN + "- [a](b.md)\n"), [])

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

    def test_script_cannot_be_closed_by_a_title(self):
        self.assertNotIn("</script><i>", pp.render_html(pp.parse_text(EN.replace("Checkout flow", "a</script><i>"))))

    def test_old_side_section_still_shows(self):
        w = pp.render_widget(pp.parse_text(FA + "\n## شاخه‌های فرعی\n- [ ] کار جدا — از ۱.۲\n- [ ] بی‌مبدأ\n"))
        self.assertIn("مورد فرعی از ۱.۲", w)
        self.assertIn("بی‌مبدأ", w)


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
        self.write("shop.md", "")
        self.assertEqual(self.get("/frag/shop")[0], 500)

    def test_port_is_not_shared(self):
        with self.assertRaises(OSError):
            ps.Server(self.srv.server_address, ps.make_handler(ps.Plans(self.dir))).server_close()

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
