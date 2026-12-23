---
description: Run a phase gate - workflow test, full suites, simulator walk-through, gate report - then wait for the sign-off
argument-hint: "<phase number>"
---

Run the gate of Phase $ARGUMENTS on branch `chore/phase-$ARGUMENTS-gate`, as the last item of the phase in `docs/DEVELOPMENT_ROADMAP.md`. Follow the Phase 4 gate as the model: `docs/gates/PHASE_4_GATE.md` and D-133.

1. **The phase's workflow as one test,** over the API, in `backend/tests/workflows/`, as the people would act. Races the phase's rules depend on get a test with two real transactions.
2. **The walk-through** on a simulator with `.claude/walk/` (its README has every step and trap): the phase's workflow in English and Arabic, light and dark, as each role. Look at every picture. A fault is fixed in the repo with a test, and its pictures are taken again.
3. **The full suites, once, one at a time, at low priority,** on the gate's last commit: `scripts/ci/backend-checks.sh` (output to a file; it takes about 72 minutes), the steps of `scripts/ci/mobile-checks.sh` one by one without `npm ci`, then `scripts/ci/repository-checks.sh`. Each failure is fixed with its cause named; new advisories are reported to the owner with what they reach.
4. **The gate report,** `docs/gates/PHASE_$ARGUMENTS_GATE.md`, like Phase 4's: what was delivered, each acceptance criterion with its tests, the walk-through with its pictures (`report.py`), what the gate found, the checks with their numbers, the open questions for the owner, and the sign-off section left pending.
5. **Docs:** a D-number for the gate, IMPLEMENTATION_STATUS, DEVELOPMENT_ROADMAP (the gate row done, the sign-off unticked), PROJECT_CONTEXT, TESTING, CHANGELOG, and CLAUDE.md's table of docs.
6. **Commit, scan for secrets** (gitleaks on the branch's commits), fast-forward into `main` if the owner's words cover it, and give the Rule §29 report. **Stop there.** The next phase waits for the owner's sign-off in their own words.
