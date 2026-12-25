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

Ask “where are we in the plan?” and Claude opens the plan's live page in its browser pane, with two or three lines in the chat: where you stand, and any commits the plan does not show yet.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/readme/plan-dark.png">
    <img src="assets/readme/plan-light.png" alt="A plan page: progress ring, goal, a waiting-for-you line, and one card per step with icon buttons on every open item" width="88%">
  </picture>
</p>

<p align="center"><sub>The real page, drawn from the sample plan below. A Persian plan gives the same page in Persian, right to left.</sub></p>

- **Open work first.** Long items become one-line headlines that open on request, finished work is folded away, and an item that waits for another one says so.
- **It follows the file.** The page checks its plan every 2 seconds while you can see it, redraws itself, keeps what you had opened, and highlights what changed. A refresh costs no tokens.
- **Nothing is hidden.** Every line of the main plan is on the page or listed as a problem. Commits made in the project after the plan last changed are listed at the end.
- **Buttons carry the context.** Outside the chat a button cannot send a message, so it copies one: paste it into the conversation and Claude carries on from that item.

The page is read-only, listens on your own machine only, and loads nothing from the network. The first page lists every plan in `docs/plans`.

Ask for the cards in the chat and you get a compact version there, with open work only. Where there is no browser pane (Claude Code in a terminal), or when you ask for text, Claude answers in a few lines instead.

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

## Where we are
The payment form works; one decision is waiting for you.

## Main plan

- [x] **1. Cart and totals**
  - [x] 1.1 Cart page with quantities (v1.0)
  - [x] 1.2 Tax and shipping in the total (v1.1)
- [~] **2. Payment form**
  - [x] 2.1 Card fields and validation (v1.2)
  - [x] 2.2 Test payment in the sandbox (log 2026-12-10)
  - [ ] 2.3 Saved cards for returning customers
  - [?] 2.4 Your decision: retry a declined card once, or never — 3 of 40 test declines passed on retry (new step from 2.2, 2026-12-12)
  - [!] 2.5 Your action: make one real payment with your own card — the result shows in the payment log
- [ ] **3. Receipts by email**
  - [ ] 3.1 Receipt template
  - [ ] 3.2 Resend button for support
```

## Install

Clone it into your personal skills folder:

```bash
git clone https://github.com/PersianXM/masir ~/.claude/skills/masir
```

In Windows PowerShell:

```powershell
git clone https://github.com/PersianXM/masir "$HOME\.claude\skills\masir"
```

Or keep it anywhere and link the folder there. On Windows:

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

The scripts also run on their own, from your project's folder (use `python3` where there is no `python`):

```bash
python <skill-folder>/scripts/plan_progress.py docs/plans/<name>.md              # text summary
python <skill-folder>/scripts/plan_progress.py docs/plans/<name>.md --check      # find mistakes in the plan file
python <skill-folder>/scripts/plan_progress.py docs/plans/<name>.md --json       # numbers for other tools
python <skill-folder>/scripts/plan_progress.py docs/plans/<name>.md --html out.html
python <skill-folder>/scripts/plan_progress.py docs/plans/<name>.md --widget widget.html
python <skill-folder>/scripts/plan_server.py docs/plans --port 8765                 # live page: http://127.0.0.1:8765/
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

Claude adds this entry itself the first time you ask “where are we?”, if it is missing. After that the same question opens the page. Two projects open at once need two ports; the server says so when a port is taken.

### Check a plan

`--check` finds what makes a plan quietly wrong, and names the line: an item with an unknown mark that is not being counted, text the page cannot show, a step ticked while work under it is open, a tick without evidence, a repeated number, or a tree that disagrees with the list. It exits with code 1 when the numbers cannot be trusted, so it also fits a commit hook or CI. Claude runs it whenever it updates a plan.

## Files

| Path | Purpose |
|---|---|
| [`SKILL.md`](SKILL.md) | What Claude does and when: creating a plan, answering “where are we?” with the live page, new work mid-way, starting sessions, closing the loop. |
| [`assets/plan-template.en.md`](assets/plan-template.en.md), [`assets/plan-template.md`](assets/plan-template.md) | The plan file layout in English and Persian. The heading language sets the language and direction of every view. |
| [`references/button-messages.md`](references/button-messages.md) | What Claude does when a plan button's message arrives. |
| `assets/view/` | Styles and scripts of the cards and the page. |
| [`scripts/plan_progress.py`](scripts/plan_progress.py) | Reads a plan and prints a summary, `--check` results or `--json`, or writes an `--html` page or a `--widget`. Standard library only; never changes the plan. |
| [`scripts/plan_server.py`](scripts/plan_server.py) | Live page on `127.0.0.1`: every plan as cards that redraw themselves when the file changes; buttons copy their message. Standard library only, read-only. |
| [`tests/test_masir.py`](tests/test_masir.py) | Offline tests: `python tests/test_masir.py`. |
| `assets/readme/` | The images on this page. |

## License

MIT, see [LICENSE](LICENSE).

<p align="center"><sub>Built for <a href="https://claude.com/claude-code">Claude Code</a>. Not an official Anthropic project.</sub></p>
