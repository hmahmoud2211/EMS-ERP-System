---
description: Pick the work up where it stopped ("continue in phases")
---

Resume the EMS ERP work where it stopped, as `.claude/rules/working-agreement.md` describes.

1. Read `docs/IMPLEMENTATION_STATUS.md` ("Current Phase", the last rows of "Completed", "Next Recommended Task"), then run `git status`, `git branch --show-current`, and `git log --oneline -15`.
2. Say in two or three lines where the work stands: the phase, whether it is signed off, the last item done, any branch not yet in `main`, and anything uncommitted.
3. If the next step needs the owner (a sign-off, an open question, a push), say so and stop.
4. Otherwise continue with the next item, following `/next-item`.

$ARGUMENTS
