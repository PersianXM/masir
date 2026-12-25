---
name: masir
description: Keeps one living plan file per multi-step project (docs/plans/NAME.md) so the way from start to goal never gets lost while work grows. Use when the user asks to make or update a project plan, asks where a project stands (for example "where are we in the plan", «کجای پلنیم؟», «چی مونده؟», «چه کارهایی انجام شده؟»), wants the plan tree or roadmap view, clicks a plan item button («ادامه در جلسهٔ جدید», «تصمیم در جلسهٔ جدید», «انجام دادم، ادامه در جلسهٔ جدید» or «همین‌جا»; messages starting «پلن … — مورد …» or "Plan … — item …"), when work on a project that has a plan file finishes a step, or when new work shows up in the middle of planned work.
---

# Masir (مسیر) — project plan

One Markdown file per project, in the project's repo at `docs/plans/<name>.md` (kebab-case name, e.g. `checkout-flow.md`). It holds a fixed goal and every step needed to reach it, including steps found along the way and what waits for the owner. The file is the single source of truth; every view (tree, cards, percentages) is generated from it, never typed by hand.

Write the plan in the user's language (Persian for a Persian-speaking owner; keep code names, versions and paths in Latin). Use the headings of the template exactly (`assets/plan-template.md` in Persian, `assets/plan-template.en.md` in English): `scripts/plan_progress.py` finds sections by them. The language of the main-plan heading sets the language, direction and button messages of every view.

## Status markers
- `[x]` done and proven (code, test, log or a real result). Never tick from intent alone.
- `[~]` in progress or partly done
- `[ ]` not started
- `[?]` waiting for an owner **decision** (a choice, numbers, a threshold). A session can prepare it: analyse the data, lay out the options with evidence, then ask.
- `[!]` waiting for an owner **action** outside the program (a real order or cancel, keeping the app running to collect data, handing over logs, a manual test). Only the owner can do it; afterwards a session takes their result and goes on.

Wording of `[?]` and `[!]` items (the owner often reads them without the rest of the plan):
- Start with what is asked, in plain words a non-programmer understands: «تصمیم شما: <what to choose>» or «کار شما: <what to do>». Never a bare label such as «عدد ۱ از مالک», «سؤال ۲» or «مورد باز»: the label says who and which number, not what.
- Then, after « — », one short line of why or what is known so far (the evidence, a recommendation, «احتمالاً لازم نیست»). Code names, log fields and versions go there or in brackets, never in the opening words.
- For `[!]` say where the result will show, so the next session can check it (a log record, a file, a screen).
- Examples: «تصمیم شما: سفارش چند ثانیه پیش از بازگشایی بررسی شود — …»; «کار شما: یک لغو واقعی با دکمهٔ جدید — نتیجه در لاگ `order/cancelResult`».
- In an English plan the same items start "Your decision: …" and "Your action: …".
- When you touch a plan whose `[?]`/`[!]` items are worded the old way, offer to reword them; reword only on the owner's yes.

Every item ends with its evidence in parentheses: version, commit, date, or file.

Put what the item is in its first clause, short enough to be read as a headline (up to about 100 characters), then « — » or a full stop, then the details. The views show the headline and open the rest on request. Longer evidence goes in plain bullets under the item; the page shows them with its details. An item that must wait for another says so with its number («پس از ۲.۹», "after 2.9"): the views mark it while that item is open.

A step that was not in the first plan but turned out to be needed on the way ends with «(گام تازه، YYYY-MM-DD)», optionally «(گام تازه از ۲.۹، YYYY-MM-DD)»; in English "(new step from 2.9, YYYY-MM-DD)". The views show a small «تازه» tag on it and count such steps in the header, so the plan's growth stays visible.

## 1. Create a plan
1. Ask for the project name and its one-sentence goal if they are not clear. The goal is fixed after this.
2. Build the history from real sources: `git log --oneline`, the changelog, module docs, handoff notes, memory files. Never invent steps or statuses.
3. Copy the template in the user's language to `docs/plans/<name>.md` and fill it: 3 to 6 main steps and the sub-steps under them. Work in the history that did not serve the goal stays out of the plan (it is in the changelog).
4. If the project has a `CLAUDE.md`, add once: a routing row pointing to `docs/plans/`, and to the change workflow "update the plan in the same change".
5. Run `python <skill-dir>/scripts/plan_progress.py docs/plans/<name>.md --check`, fix what it reports, then open the live page (section 7). Tell the user which parts of the main plan you inferred and ask them to correct it.

## 2. "Where are we?"
The default answer is the live page (section 7), not a text report, whenever the browser pane tools (`preview_start`, `navigate`) are available:
1. Run `plan_progress.py <plan>` for the numbers and `git log --oneline <last commit that touched the plan>..HEAD`, to catch work not ticked yet. The page lists the same commits at its end. Read the plan file itself only if you need more than that.
2. Make sure the project's `.claude/launch.json` has the `masir-plans` entry (section 7); add it if missing.
3. `preview_start` with name `masir-plans` (it reuses a running server), then `navigate` to `http://localhost:<port>/p/<name>`. With several plans and no clear one, open the list page `/` instead. If `show_pane` is available, bring the browser pane forward.
4. In the chat write only two or three lines: which plan is open in the browser pane, the one-line position (done of total, what waits for the user), and any commits after the last update that are not in the plan, with an offer to add them. Do not repeat the plan in text: the page shows it and keeps itself current.

Answer in text (a few lines: done, current position, what is left, what waits for the user) only when there is no browser pane (terminal or CLI), the server cannot start, or the user asks for text.

## 3. New work shows up mid-work
The plan holds only steps toward the goal; there is no «side branches» section. Ask one question: is this work needed to reach the goal?
- **Needed** (a bug that blocks the goal, a missing piece, a decision the next step depends on): it is a step. Add it under the step it came from with the next free number and «(گام تازه، YYYY-MM-DD)», and tell the user in one line before starting it: «این کار برای رسیدن به هدف لازم است؛ گام تازهٔ N.M زیر مرحلهٔ N شد». The user chooses when: now, later, or in its own session. Progress goes down a little; that is the honest number.
- **Not needed for this goal** (a tool, a tidy-up, another feature released at the same time): it does not enter this plan. Record it where the project records such work (changelog, known issues), or give it its own plan if it is large. Say so in one line.
- Changing the goal, or removing or replacing an existing step, needs the user's decision first.

Old plans may still have a «شاخه‌های فرعی» section. When you touch one, offer to move it: needed items become new steps (with their origin and date), the rest leave the plan. The same goes for a «منتظر مالک» section: it is a second list that goes stale, so what is still open becomes `[?]` and `[!]` items. Show the list first; move only on the user's yes.

## 4. End of a task
In the same change (same commit) as the work: tick the items with their evidence, move «الان کجاییم», update the Mermaid tree's classes, update «آخرین به‌روزرسانی», and run `plan_progress.py <plan> --check`. Every line of the main plan is either shown in the views or reported here. An `error` means the numbers are wrong: fix it before the commit. For a `warn`, fix the ones this change caused and only mention the older ones.

Keep the two header lines short, because the views show them at the top:
- «آخرین به‌روزرسانی:» only the date, Gregorian and Jalali, e.g. `2026-12-10 (۱۹ آذر ۱۴۰۵)`. Sources and reasons go in the items, not here.
- «الان کجاییم»: the first line is one plain sentence of at most about 12 words that a non-programmer understands, e.g. «منتظر دو تصمیم شما در مرحلهٔ ۳». No code names, numbers or log fields in it. Details, if needed, go in short bullets below it; the views show only the first sentence.

## 5. Tree or card view
Run `python <skill-dir>/scripts/plan_progress.py docs/plans/<name>.md --html <out.html>`. It writes the live page's view as one self-contained file that does not update itself. Put the output in the scratchpad or a folder the user can open, and send or show it. `--json` gives the numbers for other uses. Do not hand-type percentages anywhere.

## 6. Clickable view in the chat (continue an item here or in a new session)
When the user wants to see the plan inside the conversation, or to pick an item to work on:
1. Run `python <skill-dir>/scripts/plan_progress.py docs/plans/<name>.md --widget <scratchpad>/plan_widget.html`.
2. The widget holds open work only, with done work as a count, to keep it small. Read that file and pass its content unchanged as `widget_code` to `show_widget` (call the visualize `read_me` first if it was not called in this conversation). Do not edit the numbers or rows by hand.
3. Every open item has two icon buttons: a main one that opens a new session, and a quiet «همین‌جا» for small work or work that builds on this conversation. A click puts a message in the user's box, which they send.

**When such a message arrives** (it starts «پلن … — مورد …» or "Plan … — item …"), read `references/button-messages.md` first and follow it. It is the user's own request and it says where the work happens.

## 7. Live page in Claude's browser (no tokens per refresh)
This is the default view for status questions (section 2), and for any time the user wants to watch a plan without rebuilding the chat widget:
1. In the project, add a `.claude/launch.json` configuration once (keep it out of git if `.claude/` is ignored):
   `{"name": "masir-plans", "runtimeExecutable": "python", "runtimeArgs": ["<skill-dir>/scripts/plan_server.py", "docs/plans", "--port", "8765"], "port": 8765}`.
   The port belongs to one project. If the server says it is already running for this folder (another session started it), just `navigate` to the address it prints. If it says the port is not free, another project's page is using it: give this project the next port (8766, …) in both places of the entry, and use that port from then on. The page shows the project's name at the top.
2. Start it with the browser pane's `preview_start` (name `masir-plans`). The list page shows every plan with its position and what waits for the user; `/p/<name>` shows one plan.
3. While it is visible the page checks its file every 2 seconds. When the file changes it redraws itself, keeps what the user had opened, and highlights the items that changed. So after work that updates the plan nothing has to be re-sent: do not rebuild the chat widget to refresh it, point the user to the page.
4. Open work is shown and done work is folded under it. «منتظر شما» in the header jumps to each waiting item. At the end the page lists the whole project's commits after the plan file last changed (Markdown-only commits left out; many may belong to other work) and what `--check` found, if anything.
5. Outside the chat a button cannot send a message: it copies the same message, and the user pastes it in the conversation, which then follows `references/button-messages.md` as if the button were clicked. If the browser refuses to copy, the page shows the text to copy by hand.
6. The server listens on 127.0.0.1 only, refuses other host names, never writes anything, and loads nothing from the network. After an update of this skill, restart a running server (`preview_stop`, `preview_start`).

## Rules
- The plan states only what code, tests or logs prove, like any other doc in the project.
- Keep the Mermaid tree small: goal, main steps, the current sub-steps. Details live in the lists.
- One plan per project. A project that ends gets `وضعیت: بسته` under its goal; keep the file as history.
