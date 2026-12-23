---
description: Build the next roadmap item (or the one named) on its own branch, to its acceptance criterion
argument-hint: "[item id, such as P5-01]"
---

Build roadmap item $ARGUMENTS (or the next one in `docs/IMPLEMENTATION_STATUS.md` if none is named), following CLAUDE.md's workflow (Rule §28) and `.claude/rules/working-agreement.md`.

1. **Check it may start:** its phase is signed off, and the previous item is in `main`. If the finished branch isn't, fast-forward it only when the owner's words cover that.
2. **Branch:** from `main`, `feature/<scope>`.
3. **Read** the item's row and the phase's criteria in `docs/DEVELOPMENT_ROADMAP.md`, the requirements it serves, and the docs it touches (PERMISSIONS, DATABASE_SCHEMA, API_CONVENTIONS, BUSINESS_WORKFLOWS, SCREEN_INVENTORY). Look for what exists to reuse: `docs/COMPONENT_LIBRARY.md`, `mobile/src/components/`, `backend/app/shared/`, and the nearest module built the same way.
4. **Plan** the files, then build: the migration, then the backend (router → service → repository), then the app from shared components. Permissions are checked in the API. No screen over 150 lines.
5. **Commit** small Conventional Commits as you go.
6. **Check** with `/item-checks`.
7. **Docs:** IMPLEMENTATION_STATUS (a row in "Completed", Test Status, Next Recommended Task), DECISIONS (a new D-number for the item's decisions), CHANGELOG, and every doc the item changed.
8. **Report** with the Rule §29 headings. Don't merge into `main` until the owner says, unless they asked to continue to the end of the phase.
