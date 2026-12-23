# .claude: everything Claude uses to work on EMS ERP

Claude Code reads this folder at the start of every session, so every session on every machine starts the same: the same rules, the same way of driving the work, and the same tools.

| Path | What it is | Loaded |
|---|---|---|
| `../CLAUDE.md` | The project's mandatory engineering rules, in short (the full ones: `docs/DEVELOPMENT_RULES.md`) | Every session, by Claude Code |
| `rules/working-agreement.md` | How the owner works with Claude: what their words authorize, what to ask first, keeping the computer light, reports, privacy, and what was learned | Every session, imported by CLAUDE.md |
| `commands/` | Slash commands for the usual steps: `/resume`, `/next-item`, `/item-checks`, `/phase-gate`, `/sign-off` | When typed |
| `walk/` | The simulator walk-through kit for phase gates ([its README](walk/README.md)) | When a gate runs |
| `settings.local.json` | This computer's own permissions and settings, if there is one. Git ignores it; it never leaves the computer | By Claude Code, on this computer |

**Where the work stands** is never kept here: it is `docs/IMPLEMENTATION_STATUS.md` and the git history. `/resume` reads them.

**Memory on one computer.** Claude Code also keeps memory notes per computer, outside the repository. They point here, and hold only what belongs to that computer (such as its local database). A standing instruction from the owner goes into `rules/working-agreement.md`, so that every computer gets it.

**Nothing secret is kept here.** The walk-through's passwords, pictures, and logs stay in `~/.cache/ems-erp-gate`, outside the repository.
