---
name: masir
description: Keeps one living plan file per multi-step project (docs/plans/NAME.md) so the main plan never gets lost in side branches. Use when the user asks to make or update a project plan, asks where a project stands (for example "where are we in the plan", «کجای پلنیم؟», «چی مونده؟», «چه کارهایی انجام شده؟»), wants the plan tree or roadmap view, clicks a plan item button («ادامه در جلسهٔ جدید», «تصمیم در جلسهٔ جدید», «انجام دادم، ادامه در جلسهٔ جدید» or «همین‌جا»; messages starting «پلن … — مورد …»), when work on a project that has a plan file finishes a step, or when a new side task shows up in the middle of planned work.
---

# Masir (مسیر) — project plan

One Markdown file per project, in the project's repo at `docs/plans/<name>.md` (kebab-case name, e.g. `checkout-flow.md`). It holds a fixed goal, the main plan, side branches with the step each came from, and what waits for the owner. The file is the single source of truth; every view (tree, cards, percentages) is generated from it, never typed by hand.

Write the plan in the user's language (Persian for a Persian-speaking owner; keep code names, versions and paths in Latin). Use the headings from `assets/plan-template.md` exactly: `scripts/plan_progress.py` finds sections by them.

## Status markers
- `[x]` done and proven (code, test, log or a real result). Never tick from intent alone.
- `[~]` in progress or partly done
- `[ ]` not started
- `[?]` waiting for an owner **decision** (a choice, numbers, a threshold). A session can prepare it: analyse the data, lay out the options with evidence, then ask.
- `[!]` waiting for an owner **action** outside the program (a real order or cancel, keeping the app running to collect data, handing over logs, a manual test). Only the owner can do it; afterwards a session takes their result and goes on.

Wording of `[?]` and `[!]` items (the owner reads them in the «منتظر شما» card, often without the rest of the plan):
- Start with what is asked, in plain words a non-programmer understands: «تصمیم شما: <what to choose>» or «کار شما: <what to do>». Never a bare label such as «عدد ۱ از مالک», «سؤال ۲» or «مورد باز»: the label says who and which number, not what.
- Then, after « — », one short line of why or what is known so far (the evidence, a recommendation, «احتمالاً لازم نیست»). Code names, log fields and versions go there or in brackets, never in the opening words.
- For `[!]` say where the result will show, so the next session can check it (a log record, a file, a screen).
- Examples: «تصمیم شما: سفارش چند ثانیه پیش از بازگشایی بررسی شود — …»; «کار شما: یک لغو واقعی با دکمهٔ جدید — نتیجه در لاگ `order/cancelResult`».
- When you touch a plan whose `[?]`/`[!]` items are worded the old way, offer to reword them; reword only on the owner's yes.

Every item ends with its evidence in parentheses: version, commit, date, or file.

## 1. Create a plan
1. Ask for the project name and its one-sentence goal if they are not clear. The goal is fixed after this.
2. Build the history from real sources: `git log --oneline`, the changelog, module docs, handoff notes, memory files. Never invent steps or statuses.
3. Copy `assets/plan-template.md` to `docs/plans/<name>.md` and fill it: 3 to 6 main steps, sub-steps under them, side branches separately with their origin step («— از ۲.۸» / "— from 2.8").
4. If the project has a `CLAUDE.md`, add once: a routing row pointing to `docs/plans/`, and to the change workflow "update the plan in the same change".
5. Run `python <skill-dir>/scripts/plan_progress.py docs/plans/<name>.md` and show the summary. Tell the user which parts of the main plan you inferred and ask them to correct it.

## 2. "Where are we?"
Read the plan file (and `git log` since its «آخرین به‌روزرسانی» date to catch work not ticked yet). Run the script for the numbers. Answer in a few lines: done, current position, what is left, what waits for the user. If commits after the last update are not in the plan, say so and offer to add them.

## 3. A side task shows up mid-work
Before starting it, tell the user in one line: «این شاخهٔ فرعی است و از مرحلهٔ N بیرون می‌زند». Let them choose: do it now, park it in «شاخه‌های فرعی», or run it in its own session. Then record it under «شاخه‌های فرعی» with its origin step. Never let a side task silently replace a main step. Changing the main plan needs the user's decision.

## 4. End of a task
In the same change (same commit) as the work: tick the items with their evidence, move «الان کجاییم», update the Mermaid tree's classes, update «آخرین به‌روزرسانی», and run the script to check the file still parses.

Keep the two header lines short, because the views show them at the top:
- «آخرین به‌روزرسانی:» only the date, Gregorian and Jalali, e.g. `2026-12-10 (۱۹ آذر ۱۴۰۵)`. Sources and reasons go in the items, not here.
- «الان کجاییم»: the first line is one plain sentence of at most about 12 words that a non-programmer understands, e.g. «منتظر دو تصمیم شما در مرحلهٔ ۳». No code names, numbers or log fields in it. Details, if needed, go in short bullets below it; the views show only the first sentence.

## 5. Tree or card view
Run `python <skill-dir>/scripts/plan_progress.py docs/plans/<name>.md --html <out.html>`. It writes a self-contained RTL page: a progress ring, one card per main step with its bar and sub-items, side branches under the step they came from, and a legend. Put the output in the scratchpad or a folder the user can open, and send or show it. `--json` gives the numbers for other uses. Do not hand-type percentages anywhere.

## 6. Clickable view in the chat (continue an item here or in a new session)
When the user wants to see the plan inside the conversation, or to pick an item to work on:
1. Run `python <skill-dir>/scripts/plan_progress.py docs/plans/<name>.md --widget <scratchpad>/plan_widget.html`.
2. Read that file and pass its content unchanged as `widget_code` to `show_widget` (call the visualize `read_me` first if it was not called in this conversation). Do not edit the numbers or rows by hand.
3. Every leaf item that is not done has two icon buttons (the name shows on hover and to screen readers; a legend under the cards explains the icons): a main one that opens a new session, and a quiet «همین‌جا» (`ti-message-2`) for small work or work that builds on this conversation. A click puts a message in the user's box, which they send:

   | Item | Main button (icon) | Message (new session / «همین‌جا») |
   |---|---|---|
   | `[ ]` `[~]` | «ادامه در جلسهٔ جدید» (`ti-external-link`, clay) | «پلن <name> — مورد <id> را در یک جلسهٔ جدید ادامه بده: <text>» / «… را همین‌جا ادامه بده: …» |
   | `[?]` decision | «تصمیم در جلسهٔ جدید» (`ti-scale`, brick red) | «پلن <name> — مورد <id>: تصمیم را در یک جلسهٔ جدید بگیریم: <text>» / «…: تصمیم را همین‌جا بگیریم: …» |
   | `[!]` owner action | «انجام دادم، ادامه در جلسهٔ جدید» (`ti-checks`, rust) | «پلن <name> — مورد <id> را انجام دادم؛ در یک جلسهٔ جدید ادامه بده: <text>» / «… انجام دادم؛ همین‌جا ادامه بده: …» |

   A card «منتظر شما» at the top lists every `[?]` (تصمیم‌ها) and `[!]` (کارهای شما) item, side branches included; their buttons are in their step's card.
   Side branches: a done one is a small ✓ chip under its origin step's card. One that is not done gets a full row in that card (status icon, a «فرعی» tag, both buttons; message «پلن <name> — مورد فرعی از <origin>: …»); one with no origin step goes in a «شاخه‌های فرعی» card. Tag every side branch «— از N.M» so it lands under the right step.
4. A decision or an owner's result very often leads to a code change, so both get a session of their own like any other item. The difference is only how the session starts (below).

### «همین‌جا» message
1. Check the item as in the new-session flow below: if it is `[x]`, or depends on unfinished items or a live event, say so in one line before working. A decision or owner-action item starts here the same way the new session would (step 3 below).
2. If the item is clearly large (many files, a new feature, hours of work) or this conversation is already long, say so in one line and suggest the new-session button; go on here if the user insists.
3. Otherwise work on it here, following the project's `CLAUDE.md`. At the end, tick the item in the plan with its evidence in the same commit (section 4), and treat any side task by section 3.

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
   - «if a side task shows up, ask the owner before starting it and record it under «شاخه‌های فرعی»».
5. Start it with `start_session`: `initiation` "user_asked", `context` "fresh", a short title naming the item (Persian if the owner names sessions in Persian). Branch and worktree: follow the project's rules (a project that commits straight to main gets `use_worktree: false`; then tell the brief to touch only this item's files and to check `git status` before committing).
6. Reply in one or two lines with a link to the new session. When its report comes back, check the plan file and the commit before telling the user the item is done.
7. Then close the loop on that session:
   - If the item is fully done (ticked in the plan, committed, nothing left open in that session), make the closing question of your reply the offer to archive it, with its link: «جلسهٔ [<title>](#<id>) کارش تمام شده؛ آرشیوش کنم؟». Archive it (`archive_session`) only on the user's yes, never on your own.
   - If something is still open there (a result expected from a later morning, a question waiting for the user, uncommitted work), do not offer to archive; say in one line what keeps it open.
   - This offer is the closing question, not a «کجای پلنیم؟» suggestion: the plan status already went into the reply.

## Rules
- The plan states only what code, tests or logs prove, like any other doc in the project.
- Keep the Mermaid tree small: goal, main steps, the current sub-steps, side branches. Details live in the lists.
- One plan per project. A project that ends gets `وضعیت: بسته` under its goal; keep the file as history.
