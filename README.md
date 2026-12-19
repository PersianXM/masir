<p align="center">
  <img src="assets/readme/banner.svg" alt="masir — a living plan for every multi-step project, kept by Claude Code" width="100%">
</p>

<p align="center">
  <a href="https://claude.com/claude-code"><img alt="Claude Code skill" src="https://img.shields.io/badge/Claude_Code-skill-D97757?style=flat-square&labelColor=141413"></a>
  <img alt="Python 3, standard library only" src="https://img.shields.io/badge/Python_3-standard_library_only-6B7F4E?style=flat-square&labelColor=141413">
  <img alt="No dependencies" src="https://img.shields.io/badge/dependencies-none-87867F?style=flat-square&labelColor=141413">
  <a href="LICENSE"><img alt="MIT license" src="https://img.shields.io/badge/license-MIT-C27C3E?style=flat-square&labelColor=141413"></a>
</p>

<p align="center"><i><b>masir</b> (مسیر) is Persian for “path”: the way from where a project starts to where it has to end up.</i></p>

---

## Why

Long projects drift. A bug turns up halfway, a test needs a tool, a decision waits on someone, and a few sessions later nobody can say what is done, what is left, or who is holding things up.

**masir** gives every multi-step project one plan file in its own repository, and teaches Claude Code to keep it honest:

<table>
  <tr>
    <td width="33%" valign="top">
      <h4>One source of truth</h4>
      <code>docs/plans/&lt;name&gt;.md</code> holds a fixed goal, the steps to reach it, and what waits on you. Every view is generated from it, never typed by hand.
    </td>
    <td width="33%" valign="top">
      <h4>Progress from evidence</h4>
      A step is ticked only when a commit, a test, a log or a real result proves it, in the same commit as the work.
    </td>
    <td width="33%" valign="top">
      <h4>Growth stays visible</h4>
      Work the goal needs becomes a new step, tagged <i>new</i> with its date. Work it does not need stays out of the plan.
    </td>
  </tr>
  <tr>
    <td valign="top">
      <h4>Decisions in plain words</h4>
      Open questions start with “Your decision: …” and say what is to be chosen, with the evidence right after.
    </td>
    <td valign="top">
      <h4>Continue any step</h4>
      Every open item has two buttons: keep going in this conversation, or start a fresh session with a ready brief.
    </td>
    <td valign="top">
      <h4>Close the loop</h4>
      When a side session reports back, Claude checks the plan and the commit, then offers to archive that session.
    </td>
  </tr>
  <tr>
    <td colspan="3" valign="top">
      <h4>A live page, no tokens per refresh</h4>
      Open the plans in Claude's browser pane: the page redraws itself whenever the plan file changes, so watching progress never means rebuilding the chat widget. Its buttons copy the same messages, ready to paste into the conversation.
    </td>
  </tr>
</table>

## See it

Ask “where are we in the plan?” and Claude opens the plan's live page in its browser pane (below), with two or three lines in the chat: where you stand, and any commits the plan does not show yet. Ask for the cards in the chat and you get this inside the Claude desktop app:

<p align="center">
  <img src="assets/readme/widget-preview.svg" alt="The plan widget: a progress ring, a waiting-for-you line, and a step card whose open items have icon buttons" width="88%">
</p>

<p align="center"><sub>Shown in English here. The real views are right-to-left with Persian labels, the language this skill was first built for.</sub></p>

### A live page that refreshes itself

This is what “where are we?” opens by default. Rebuilding the chat widget after every change costs tokens, so `scripts/plan_server.py` serves the same cards on `127.0.0.1`, in Claude's own browser pane:

- the first page lists every plan in `docs/plans` with its progress;
- each plan page checks its file every 2 seconds and redraws itself when the file changes, so a refresh costs nothing;
- outside the chat a button cannot send a message, so it copies the message instead: paste it into the conversation and Claude carries on as if the button was clicked.

It only reads the plans, and it listens on your own machine only. Where there is no browser pane (Claude Code in a terminal), or when you ask for text, Claude answers in a few lines instead.

The same plan can also be written out as a self-contained HTML page (`--html`) to open in any browser or share.

## How it works

```mermaid
%%{init: {'theme':'base','themeVariables':{'primaryColor':'#F0EEE6','primaryTextColor':'#141413','primaryBorderColor':'#D97757','lineColor':'#87867F','secondaryColor':'#FFFFFF','tertiaryColor':'#FAF9F5','fontFamily':'Georgia, serif'}}}%%
flowchart LR
  A["Plan file<br/>docs/plans/name.md"] --> B["plan_progress.py<br/>reads, never writes"]
  B --> C["Text summary<br/>(no browser pane)"]
  B --> D["HTML card page"]
  B --> E["Chat widget<br/>with buttons"]
  A -. "watched every 2 s" .-> L["Live page<br/>in the browser pane"]
  Q(["“where are we?”"]) --> L
  E -- "continue here" --> F["This conversation"]
  E -- "new session" --> G["Fresh session<br/>with a brief"]
  F --> H["Work, then tick the step<br/>in the same commit"]
  G --> H
  H --> A
```

## Status marks

| Mark | Meaning | Who moves it |
|:---:|---|---|
| `[x]` | Done and proven: code, test, log or a real result | Claude, with the evidence |
| `[~]` | In progress or partly done | Claude |
| `[ ]` | Not started | — |
| `[?]` | Waiting for **your decision** (a choice, a number, a threshold) | You decide; a session prepares the options first |
| `[!]` | Waiting for **your action** outside the program (a real test, keeping something running, handing over logs) | You act; a session reads the result |

A plan file looks like this:

```markdown
# Plan: Checkout flow

Last updated: 2026-12-12

**Goal (fixed):** A customer can pay by card in under a minute, and a failed payment never charges twice.

## Main plan
- [x] **1. Cart and totals** (v1.0)
- [~] **2. Payment form**
  - [x] 2.1 Card fields and validation (v1.2)
  - [x] 2.2 Test payment in the sandbox (log 2026-12-10)
  - [ ] 2.3 Saved cards for returning customers
  - [?] 2.4 Your decision: retry a declined card once, or never — 3 of 40 test declines passed on retry (new step from 2.2, 2026-12-12)
```

## Install

Clone it into your personal skills folder:

```bash
git clone https://github.com/PersianXM/masir ~/.claude/skills/masir
```

Or keep it anywhere and link the folder into `~/.claude/skills/masir`. On Windows:

```powershell
New-Item -ItemType Junction -Path $HOME\.claude\skills\masir -Target <folder>
```

## Use

Talk to Claude Code as usual. The skill starts on its own when a project has a plan, or call it by name:

```text
/masir make a plan for <project>. Goal: <one sentence>
/masir where are we?            # opens the live page
/masir show the plan cards
```

The script also runs on its own:

```bash
python scripts/plan_progress.py docs/plans/<name>.md              # text summary
python scripts/plan_progress.py docs/plans/<name>.md --json       # numbers for other tools
python scripts/plan_progress.py docs/plans/<name>.md --html out.html
python scripts/plan_progress.py docs/plans/<name>.md --widget widget.html
python scripts/plan_server.py docs/plans --port 8765                 # live page: http://127.0.0.1:8765/
```

To open the live page in Claude's browser pane, add it once to the project's `.claude/launch.json`:

```json
{
  "version": "0.0.1",
  "configurations": [
    { "name": "masir-plans", "runtimeExecutable": "python",
      "runtimeArgs": ["<skill-folder>/scripts/plan_server.py", "docs/plans", "--port", "8765"],
      "port": 8765 }
  ]
}
```

Claude adds this entry itself the first time you ask “where are we?”, if it is missing. After that the same question opens the page.

## Files

| Path | Purpose |
|---|---|
| [`SKILL.md`](SKILL.md) | What Claude does and when: creating a plan, answering “where are we?” with the live page, new work mid-way, starting sessions, closing the loop. |
| [`assets/plan-template.md`](assets/plan-template.md) | The plan file layout. Headings are Persian by default; the script also reads `## Main plan`, `## Where we are` and `## Waiting for the owner`. |
| [`scripts/plan_progress.py`](scripts/plan_progress.py) | Reads a plan and prints a summary, `--json`, an `--html` page or a `--widget`. Standard library only; never changes the plan. |
| [`scripts/plan_server.py`](scripts/plan_server.py) | Live page on `127.0.0.1`: every plan as cards that redraw themselves when the file changes; buttons copy their message. Standard library only, read-only. |
| `assets/readme/` | The images on this page. |

## License

MIT, see [LICENSE](LICENSE).

<p align="center"><sub>Built for <a href="https://claude.com/claude-code">Claude Code</a>. Not an official Anthropic project.</sub></p>
