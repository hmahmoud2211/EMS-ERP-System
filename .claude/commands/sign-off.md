---
description: Record the owner's sign-off of a phase and switch its modules on by default
argument-hint: "<phase number> [the owner's answers to open questions]"
---

The owner has signed Phase $ARGUMENTS off. Use this only after the owner's own words say so.

1. **Branch** `chore/phase-<N>-sign-off` from `main`.
2. **Switch the phase's modules on by default:** in each module's `permissions.py`, `MODULE_FLAG` becomes `default=True` and loses its "off until" comment. Remove the tests' own helpers that switched the module on (`switched_on`) and their uses, and update `backend/tests/shared/test_configuration.py`. A test that relied on the module being off must now switch it off itself. Phase 3's `bb39324` and Phase 4's `d470fdd` are the models.
3. **Run** Ruff, mypy, then the tests of those modules, of every module that uses them, the workflows, `tests/core`, `tests/cli`, and the settings tests, at low priority.
4. **Record the sign-off,** with the owner's words: the gate report (status, the sign-off criterion met, §7, and any answers to §6), DEVELOPMENT_ROADMAP (status line, the gate row, the sign-off ticked), IMPLEMENTATION_STATUS (Current Phase, a row in "Completed", the modules table, Test Status, Next Recommended Task), MODULE_REGISTRY's flag list, the gate's D-number (amended), CLAUDE.md's table of docs, and CHANGELOG.
5. **Commit,** scan for secrets, and report. The next phase starts with writing its backlog when the owner says to start it.
