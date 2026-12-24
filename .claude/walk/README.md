# The simulator walk-through kit

The scripts that drive the app on an iOS simulator for a phase gate's walk-through (Rule §28, the gate reports in `docs/gates/`). They press the app's own buttons and type into its own fields, found by their accessibility labels, and take the pictures for the report. Everything they make is synthetic.

**Nothing secret is kept here.** A run's passwords, authenticator secrets, pictures, logs, and the app's copy go to `WORK`, which is `~/.cache/ems-erp-gate` (or `$EMS_GATE_HOME`). Its files are readable by the owner only. The gate server makes every password at random and forgets them when it stops.

## Pieces

| File | What it does |
|---|---|
| `common.py` | Paths (`REPO`, `WORK`), the ports, `call` to the API, the authenticator code (`totp`), the passwords from `WORK`, and `text` for the app's translations |
| `gate_server.py` | The API, the worker, and beat on a throwaway database and bucket, with the seed and the phase's scenario. Stops with Ctrl-C and cleans up |
| `phase<N>/scenario.py` | The synthetic records a phase's walk needs beyond the seed, made through the API |
| `setup.sh` | Copies the app to `WORK/app` with the driver in it, pointed at port 8010. `RTL=1` for Arabic |
| `driver/devAutopilot.tsx` | The driver inside the app's copy: asks `pilot.py` for each step on port 8099. Never part of the app |
| `pilot.py` | The other end: one command at a time, waiting for the screen, and simulator pictures |
| `walk.py` | What every walk does: accounts, two-step verification, language and theme, choosing, dates, pictures, and where a pass got to |
| `phase4/run.py` | Workflow A, steps 1 to 7, in parts: the example a later phase's walk follows |
| `phase4/report.py` | The report's table of pictures, as small JPEGs |
| `phase4/pdfpages.py`, `phase4/newlead.py` | The quotation's PDF pages; a fresh lead for a pass that starts again |
| `look.py`, `probe.py`, `sheet.py` | Pictures of any screens; one command to the driver; pictures side by side |

## A gate's walk, step by step

One heavy job at a time (`.claude/rules/working-agreement.md`): no test suite runs during the walk.

1. Docker is running (PostgreSQL, Redis, MinIO, Mailpit). The owner's API (8000) and Metro (8081) may stay up: the walk uses 8010, 8082, and 8099.
2. Write `phase<N>/scenario.py` and `phase<N>/run.py`, copying Phase 4's.
3. `cd backend && uv run python ../.claude/walk/gate_server.py <N>` in the background, and wait for `GATE READY`.
4. `.claude/walk/setup.sh`, then `cd ~/.cache/ems-erp-gate/app && npx expo start --port 8082` in the background.
5. Boot an iPhone simulator with Expo Go, and open `exp://127.0.0.1:8082` once.
6. `python3 .claude/walk/phase<N>/run.py en-light en-dark`. For Arabic: stop Metro, `RTL=1 .claude/walk/setup.sh`, start Metro again, then `ar-light ar-dark`.
7. Look at every picture (`WORK/shots`, with the sheets). A fault found is fixed in the repo with a test, `setup.sh` is run again, and the part is run again with `PARTS=...`.
8. `python3 .claude/walk/phase<N>/report.py` from the repository's root.
9. Tear down, in this order: shut the simulator down, stop Metro, then stop the gate server with SIGINT to its Python process and wait for `cleaned up`.

## Traps met before

- **"Open in Expo Go?" stays over the pictures** on a simulator that never answered it. Answer it once: `xcrun simctl spawn booted defaults write com.apple.launchservices.schemeapproval "com.apple.CoreSimulator.CoreSimulatorBridge-->exp" host.exp.Exponent`, then restart the simulator.
- **Work in `~/.cache`, not `/private/tmp`:** a restart clears `/private/tmp`.
- **Each authenticator code is accepted once**, and at most 5 in 5 minutes: `Walk.code` waits for a fresh 30-second step. After failures, wait 5 minutes.
- **Shut the simulator down before stopping the gate server,** or the app's WebSocket keeps the port busy.
- **Don't start Metro with `CI=1`:** it stops watching files, and the simulator shows old code.
- **Expo Go keeps the text direction from the manifest,** so Arabic needs `RTL=1 setup.sh` and a Metro restart, not only the app's switch.
- **A screen that scrolls a long way** may overshoot what the picture is for: Phase 4's Home needed `scroll(480)`, not the end.
- **Labels change with the app:** when the driver says `not found`, it lists the labels it saw. Fix the walk, not the app, unless the label is wrong for users too.
- **The driver's file pick** replaces the system's picker only after `pilot.file(...)`. `setup.sh` checks that the two lines it changes in the app are still there, and stops if they aren't.
