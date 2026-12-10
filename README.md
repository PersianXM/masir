# masir (مسیر)

A [Claude Code](https://claude.com/claude-code) skill that keeps one living plan file per multi-step project, so the main plan never gets lost when the work branches into side tasks.

یک skill برای Claude Code که برای هر پروژهٔ چندمرحله‌ای یک فایل پلن زنده نگه می‌دارد، تا وقتی کار شاخه‌های فرعی پیدا می‌کند، پلن اصلی گم نشود.

## What it does
- Keeps `docs/plans/<name>.md` in the project's repo: a fixed goal, the main plan with a status and evidence per item, side branches tagged with the step they came from, and what waits for the owner.
- Answers "where are we?" («کجای پلنیم؟») from that file and `git log`.
- Asks before a side task starts, and records it under its origin step.
- Ticks items in the same commit as the work.
- Draws the plan as cards: a self-contained RTL HTML page, or a widget inside the Claude desktop app with buttons to continue any item here or in a new session.

Status marks: `[x]` done, `[~]` in progress, `[ ]` not started, `[?]` waiting for an owner decision, `[!]` waiting for an owner action outside the program.

## Install
Clone it into your personal skills folder:

```
git clone https://github.com/PersianXM/masir ~/.claude/skills/masir
```

Or keep it elsewhere and link the folder into `~/.claude/skills/masir` (on Windows: `New-Item -ItemType Junction -Path $HOME\.claude\skills\masir -Target <folder>`).

## Use
```
/masir make a plan for <project>. Goal: <one sentence>
/masir show the plan cards
```

## Files
| Path | Purpose |
|---|---|
| `SKILL.md` | What Claude does and when. |
| `assets/plan-template.md` | The plan file layout (Persian headings; the script finds sections by them). |
| `scripts/plan_progress.py` | Reads a plan: text summary, `--json`, `--html` card page, `--widget` chat widget. Standard library only, read-only on the plan. |

## License
MIT — see [LICENSE](LICENSE).
