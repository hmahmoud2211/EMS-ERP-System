# Working agreement: how the owner works with Claude

Every session follows this, on every machine. CLAUDE.md and docs/DEVELOPMENT_RULES.md hold the engineering rules; this file holds how the work is driven, what the owner has asked for, and what was learned doing it. Where they disagree, DEVELOPMENT_RULES.md wins. Change this file when the owner gives a standing instruction ("always", "from now on", "remember"), and say so in the report.

## Where the work stands

- **Read `docs/IMPLEMENTATION_STATUS.md` first** ("Current Phase" and "Next Recommended Task"), then `git log --oneline -15` and `git status`. They are the truth about where the work stopped. Memory notes on one computer are a convenience, never the source.
- **No phase starts until the owner has signed off the one before**, in their own words ("Phase 4 signed off"). "Continue" alone is never a sign-off. A gate report waits in `docs/gates/`.

## What the owner's words authorize

| The owner says | It authorizes |
|---|---|
| "merge it into main and start P4-08" | Fast-forward the finished branch into `main` (no merge commit), a new branch for the item, the item built to its roadmap criterion in small commits, and the Rule §29 report. The next merge waits for the owner. |
| "continue phase N till its end" | The same for every remaining item of the phase, in order, each fast-forwarded into `main` once its checks pass, then the phase gate. The gate report then waits for the sign-off. |
| "continue in phases" | Resume from where the work stopped (above), within the phase that is signed off to run. |
| "Phase N signed off" | Record it (gate report §7, the roadmap, the status, CHANGELOG, CLAUDE.md's table), switch the phase's modules on by default, and stop: the next phase starts when the owner says. |
| "push" / "push to github" | Push `main` and the branches, never with force. Fetch first, and stop if GitHub has commits that aren't here. Pushing is never part of any other instruction. |

Branches: `feature/<scope>` for an item, `chore/phase-N-gate` for a gate, `chore/<summary>` for other work. Conventional Commits, ending with the co-author line the session is given.

## Always ask first

Paid services, sending data outside (any external service, upload, or post), destructive operations (deleting data, branches, databases that aren't throwaway), production deployment, force-pushing, and a business rule that isn't settled. A "continue" covers none of these.

## Keep the owner's computer light

The owner's Mac has 16 GB of memory and often runs on battery. They asked for less computing twice (2026-12-17, 2026-12-18).

- **One heavy job at a time:** a backend test run, a Jest run, or the simulator with Metro. Never two, and never two pytest processes: they share the test database.
- **Low priority:** `taskpolicy -c utility` for test runs; Jest with `--maxWorkers=2`.
- **At the end of an item:** the static checks (Ruff, format, mypy, migrations, ESLint, Prettier, TypeScript, file lengths), then only the tests of what the branch touched, plus `tests/core`, `tests/shared`, and `tests/db`. Skip pip-audit and npm audit when no dependency changed, and Jest when no app code changed. Say in the report which full runs were skipped.
- **The full suites run once,** before a phase gate, on its last commit, one at a time. A full backend run takes about 72 minutes.
- **What light runs miss:** a branch that seeds permission grants also runs `backend/app/modules/access/tests/test_templates.py`; one that adds app links or routes also runs the search and navigation tests; one that changes a module's default also runs every test of the modules that use it. New advisories appear without any dependency change, so expect them at the gate.
- **pytest may hang at exit** under Python 3.14 after printing its summary. Write its output to a file, and once the summary line is there, stop that pytest process by its id.
- **Docker Desktop** is needed for the backend tests. Start it only when needed. The owner's own containers (Hadoop) run beside it: leave them alone. Stop only the programs you started, by their task or process id.
- `/private/tmp` is cleared by a restart: commit often, and keep working files in `~/.cache/ems-erp-gate`.

## Reports and honesty

- Every task ends with the Rule §29 headings. "Testing" lists only what ran, with its numbers, and says what was skipped and why.
- A test that fails is reported with its output and fixed, never disabled. A claim in a report is checked against the code before it is written.
- Gate reports note what the gate found: fixed with a test, or recorded for the owner.

## Privacy

The owner's name, email, project, and repository never go to an outside service (a header, URL, or payload) unless they ask. Data in tests, seeds, walk-throughs, and pictures is synthetic and says so.

## Running things for the owner

- **The API for the owner's phone:** `cd backend && uv run uvicorn app.main:create_app --factory --reload --no-access-log --host 0.0.0.0`. A phone on the same Wi-Fi reaches it at the Mac's address; the app finds it without settings (D-120). `127.0.0.1` alone is reachable from the Mac only.
- **Expo Go has no SQLCipher:** `offline.store_unavailable {"reason": "not_encrypted"}` is expected there, and the app works online only. Offline work needs a development build (D-105).
- **The walk-through and gate pictures:** `.claude/walk/README.md`.
