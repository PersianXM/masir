---
name: masir
description: Keeps one living plan file per multi-step project (docs/plans/NAME.md) so the way from start to goal never gets lost while work grows. Use when the user asks to make or update a project plan, asks where a project stands (for example "where are we in the plan", «کجای پلنیم؟», «چی مونده؟», «چه کارهایی انجام شده؟»), wants the plan tree or roadmap view, clicks a plan item button («ادامه در جلسهٔ جدید», «تصمیم در جلسهٔ جدید», «انجام دادم، ادامه در جلسهٔ جدید» or «همین‌جا»; messages starting «پلن … — مورد …» or "Plan … — item …"), when work on a project that has a plan file finishes a step, or when new work shows up in the middle of planned work.
---

# Masir (مسیر) — project plan

One Markdown file per project, in the project's repo at `docs/plans/<name>.md` (kebab-case name, e.g. `checkout-flow.md`). It holds a fixed goal, the plan (every step needed to reach the goal, including steps found along the way), and what waits for the owner. The file is the single source of truth; every view (tree, cards, percentages) is generated from it, never typed by hand.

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

Put what the item is in its first clause, short enough to be read as a headline (up to about 100 characters), then « — » or a full stop, then the details. The views show the headline and open the rest on request.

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
- **Needed** (a bug that blocks the goal, a missing piece, a decision the next step depends on): it is a step. Tell the user in one line: «این کار برای رسیدن به هدف لازم است؛ گام تازهٔ N.M زیر مرحلهٔ N می‌شود». Add it under the step it came from with the next free number and «(گام تازه، YYYY-MM-DD)», then let the user choose: do it now, later, or in its own session. Progress goes down a little; that is the honest number.
- **Not needed for this goal** (a tool, a tidy-up, another feature released at the same time): it does not enter this plan. Record it where the project records such work (changelog, known issues), or give it its own plan if it is large. Say so in one line.
- Never let new work silently replace a step. Removing or replacing an existing step needs the user's decision.

Old plans may still have a «شاخه‌های فرعی» section. When you touch one, offer to move it: needed items become new steps (with their origin and date), the rest leave the plan. Show the list first; move only on the user's yes.

## 4. End of a task
In the same change (same commit) as the work: tick the items with their evidence, move «الان کجاییم», update the Mermaid tree's classes, update «آخرین به‌روزرسانی», and run `plan_progress.py <plan> --check`. An `error` means the numbers are wrong (an item with an unknown mark is not counted): fix it before the commit. A `warn` points at a tick without evidence, a parent that does not match its items, a repeated number, unclear wording, or a tree that disagrees with the list: fix the ones this change caused, and only mention the older ones.

Keep the two header lines short, because the views show them at the top:
- «آخرین به‌روزرسانی:» only the date, Gregorian and Jalali, e.g. `2026-12-10 (۱۹ آذر ۱۴۰۵)`. Sources and reasons go in the items, not here.
- «الان کجاییم»: the first line is one plain sentence of at most about 12 words that a non-programmer understands, e.g. «منتظر دو تصمیم شما در مرحلهٔ ۳». No code names, numbers or log fields in it. Details, if needed, go in short bullets below it; the views show only the first sentence.

## 5. Tree or card view
Run `python <skill-dir>/scripts/plan_progress.py docs/plans/<name>.md --html <out.html>`. It writes the live page's view as one self-contained file that does not update itself. Put the output in the scratchpad or a folder the user can open, and send or show it. `--json` gives the numbers for other uses. Do not hand-type percentages anywhere.

## 6. Clickable view in the chat (continue an item here or in a new session)
When the user wants to see the plan inside the conversation, or to pick an item to work on:
1. Run `python <skill-dir>/scripts/plan_progress.py docs/plans/<name>.md --widget <scratchpad>/plan_widget.html`.
2. The widget holds open work only, with done work as a count, to keep it small. Read that file and pass its content unchanged as `widget_code` to `show_widget` (call the visualize `read_me` first if it was not called in this conversation). Do not edit the numbers or rows by hand.
3. Every leaf item that is not done has two icon buttons (the name shows on hover and to screen readers; a legend under the cards explains the icons): a main one that opens a new session, and a quiet «همین‌جا» (`ti-message-2`) for small work or work that builds on this conversation. A click puts a message in the user's box, which they send:

   | Item | Main button (icon) | Message (new session / «همین‌جا») |
   |---|---|---|
   | `[ ]` `[~]` | «ادامه در جلسهٔ جدید» (`ti-external-link`, clay) | «پلن <name> — مورد <id> را در یک جلسهٔ جدید ادامه بده: <text>» / «… را همین‌جا ادامه بده: …» |
   | `[?]` decision | «تصمیم در جلسهٔ جدید» (`ti-scale`, brick red) | «پلن <name> — مورد <id>: تصمیم را در یک جلسهٔ جدید بگیریم: <text>» / «…: تصمیم را همین‌جا بگیریم: …» |
   | `[!]` owner action | «انجام دادم، ادامه در جلسهٔ جدید» (`ti-checks`, rust) | «پلن <name> — مورد <id> را انجام دادم؛ در یک جلسهٔ جدید ادامه بده: <text>» / «… انجام دادم؛ همین‌جا ادامه بده: …» |

   In an English plan the messages are "Plan <name> — item <id>: continue here: <text>", "…: continue in a new session: …", "…: let's decide here / in a new session: …" and "…: I did this, continue here / in a new session: …". Treat them the same way.

   The header has one line «منتظر شما: N تصمیم · M کار» counting the `[?]` and `[!]` items; the items themselves appear only once, in their step's card with their buttons (no separate list that repeats them). Steps marked «گام تازه» carry a small «تازه» tag.
   An old plan's «شاخه‌های فرعی» items still show (a ✓ chip when done, a row with buttons when not) until the plan is moved to the new form.
4. A decision or an owner's result very often leads to a code change, so both get a session of their own like any other item. The difference is only how the session starts (below).

### «همین‌جا» message
1. Check the item as in the new-session flow below: if it is `[x]`, or depends on unfinished items or a live event, say so in one line before working. A decision or owner-action item starts here the same way the new session would (step 3 below).
2. If the item is clearly large (many files, a new feature, hours of work) or this conversation is already long, say so in one line and suggest the new-session button; go on here if the user insists.
3. Otherwise work on it here, following the project's `CLAUDE.md`. At the end, tick the item in the plan with its evidence in the same commit (section 4), and treat any new work by section 3.

### «جلسهٔ جدید» message
When it arrives (it is the user's own request, sent by them), the user has already chosen where the work happens: start the new session in this same turn. Do not hold the discussion here. This conversation only checks, briefs and starts; every question about the item is asked in the new session.
1. Re-read the plan file; find the item by its id and text. Only two things stop the start, each said in one line:
   - the item is now `[x]` (done);
   - a session this one started (`list_sessions` with linked true) is already working on the same item or the same files.
2. Everything else goes into the brief, not into a question here: unfinished items it depends on («پس از ۲.۹»), something only the owner or a live event can give (logs, a market opening, a manual test, a real order or cancel), open choices about how to do it. The brief starts with «پیش از هر کاری این‌ها را از مالک بپرس:» and lists them, and tells the new session to wait for the answers before changing anything. Mention them in one line in your reply too, so the user knows what the new session will ask.
3. How the brief starts depends on the item:
   - `[ ]` `[~]`: the questions from step 2, if any, then the work.
   - `[?]` decision: «اول فقط بخوان و تحلیل کن، هیچ کدی تغییر نده»: gather the data the decision needs (logs, reports, past results named in the item), lay out the options with their evidence and your recommendation, and ask the owner. If the data is not enough yet, say what is missing and stop. Record the owner's decision in the plan with its date; change code only after the owner approves the change it leads to.
   - `[!]` owner action: «اول از مالک بپرس نتیجهٔ کارش چه بود» (what they did, what they saw), then read the logs or files that record it and put the two side by side. Propose any code change it leads to and make it only after the owner approves. Tick the item with the owner's result and the log evidence.
4. Build a self-contained brief in the user's language from the plan file and the docs it points to, never "based on the findings":
   - the fixed goal, the main step, and this item with its evidence so far;
   - the sibling items already done that this item builds on;
   - the docs and code to read first (the item's module doc, the project `CLAUDE.md` routing);
   - what done looks like for this item, and the project's own rules from its `CLAUDE.md` (tests, safety rules, branch and commit rules);
   - «at the end, tick this item in `docs/plans/<name>.md` with its evidence, in the same commit, and report what is left»;
   - «if new work shows up: if it is needed for the goal, ask the owner, then add it as a new step under this step with «(گام تازه، date)»; if not, do not add it to the plan».
5. Start it with `start_session`: `initiation` "user_asked", `context` "fresh", a short title naming the item (Persian if the owner names sessions in Persian). Branch and worktree: follow the project's rules (a project that commits straight to main gets `use_worktree: false`; then tell the brief to touch only this item's files and to check `git status` before committing).
6. Reply in one or two lines with a link to the new session. When its report comes back, check the plan file and the commit before telling the user the item is done.
7. Then close the loop on that session:
   - If the item is fully done (ticked in the plan, committed, nothing left open in that session), make the closing question of your reply the offer to archive it, with its link: «جلسهٔ [<title>](#<id>) کارش تمام شده؛ آرشیوش کنم؟». Archive it (`archive_session`) only on the user's yes, never on your own.
   - If something is still open there (a result expected from a later morning, a question waiting for the user, uncommitted work), do not offer to archive; say in one line what keeps it open.
   - This offer is the closing question, not a «کجای پلنیم؟» suggestion: the plan status already went into the reply.

## 7. Live page in Claude's browser (no tokens per refresh)
This is the default view for status questions (section 2), and for any time the user wants to watch a plan without rebuilding the chat widget:
1. In the project, add a `.claude/launch.json` configuration once (keep it out of git if `.claude/` is ignored):
   `{"name": "masir-plans", "runtimeExecutable": "python", "runtimeArgs": ["<skill-dir>/scripts/plan_server.py", "docs/plans", "--port", "8765"], "port": 8765}`.
   The port belongs to one project. If the server says the port is not free, another project's page is using it: give this project the next port (8766, …) in both places of the entry, and use that port from then on. The page shows the project's name at the top.
2. Start it with the browser pane's `preview_start` (name `masir-plans`). The list page shows every plan with its position and what waits for the user; `/p/<name>` shows one plan.
3. While it is visible the page checks its file every 2 seconds. When the file changes it redraws itself, keeps what the user had opened, and highlights the items that changed. So after work that updates the plan nothing has to be re-sent: do not rebuild the chat widget to refresh it, point the user to the page.
4. Open work is shown and done work is folded under it. «منتظر شما» in the header jumps to each waiting item. At the end the page lists the commits made after the plan file last changed (Markdown-only commits left out) and what `--check` found, if anything.
5. Outside the chat a button cannot send a message: it copies the same message, and the user pastes it in the conversation, which then follows section 6 as if the button were clicked. If the browser refuses to copy, the page shows the text to copy by hand.
6. The server listens on 127.0.0.1 only, refuses other host names, never writes anything, and loads nothing from the network. After an update of this skill, restart a running server (`preview_stop`, `preview_start`).

## Rules
- The plan states only what code, tests or logs prove, like any other doc in the project.
- Keep the Mermaid tree small: goal, main steps, the current sub-steps. Details live in the lists.
- One plan per project. A project that ends gets `وضعیت: بسته` under its goal; keep the file as history.
