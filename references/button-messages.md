# Button messages

Read this when a message from a plan button arrives, sent from the chat widget or pasted from the live page. The name is the plan's title and the path in brackets is its file, so read that file and find the item by its number and text. «موردی زیر ۳.۴» / "an item under 3.4" is an unnumbered item: find it by its text among the items under 3.4.

| Item | Main button (icon) | Message (new session / «همین‌جا») |
|---|---|---|
| `[ ]` `[~]` | «ادامه در جلسهٔ جدید» (`ti-external-link`, clay) | «پلن <title> (<file>) — مورد <id> را در یک جلسهٔ جدید ادامه بده: <text>» / «… را همین‌جا ادامه بده: …» |
| `[?]` decision | «تصمیم در جلسهٔ جدید» (`ti-scale`, brick red) | «پلن <title> (<file>) — مورد <id>: تصمیم را در یک جلسهٔ جدید بگیریم: <text>» / «…: تصمیم را همین‌جا بگیریم: …» |
| `[!]` owner action | «انجام دادم، ادامه در جلسهٔ جدید» (`ti-checks`, rust) | «پلن <title> (<file>) — مورد <id> را انجام دادم؛ در یک جلسهٔ جدید ادامه بده: <text>» / «… انجام دادم؛ همین‌جا ادامه بده: …» |

In an English plan the messages are "Plan <title> (<file>) — item <id>: continue here: <text>", "…: continue in a new session: …", "…: let's decide here / in a new session: …" and "…: I did this, continue here / in a new session: …". Treat them the same way.

A decision or an owner's result very often leads to a code change, so both can get a session of their own like any other item. Only the way the session starts differs (step 3 below).

## «همین‌جا» message
1. Check the item as in the new-session flow below: if it is `[x]`, or depends on unfinished items or a live event, say so in one line before working. A decision or owner-action item starts here the same way the new session would (step 3 below).
2. If the item is clearly large (many files, a new feature, hours of work) or this conversation is already long, say so in one line and suggest the new-session button; go on here if the user insists.
3. Otherwise work on it here, following the project's `CLAUDE.md`. At the end, tick the item in the plan with its evidence in the same commit (SKILL.md section 4), and treat any new work by section 3.

## «جلسهٔ جدید» message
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
   - «if new work shows up: if the goal needs it, add it as a new step under this step with «(گام تازه، date)» and tell the owner before starting it; if not, keep it out of the plan».
5. Start it with `start_session`: `initiation` "user_asked", `context` "fresh", a short title naming the item (Persian if the owner names sessions in Persian). Branch and worktree: follow the project's rules (a project that commits straight to main gets `use_worktree: false`; then tell the brief to touch only this item's files and to check `git status` before committing).
6. Reply in one or two lines with a link to the new session. When its report comes back, check the plan file and the commit before telling the user the item is done.
7. Then close the loop on that session:
   - If the item is fully done (ticked in the plan, committed, nothing left open in that session), make the closing question of your reply the offer to archive it, with its link: «جلسهٔ [<title>](#<id>) کارش تمام شده؛ آرشیوش کنم؟». Archive it (`archive_session`) only on the user's yes, never on your own.
   - If something is still open there (a result expected from a later morning, a question waiting for the user, uncommitted work), do not offer to archive; say in one line what keeps it open.
   - This offer is the closing question, not a «کجای پلنیم؟» suggestion: the plan status already went into the reply.
