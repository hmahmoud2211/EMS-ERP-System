"""Command-line tools for operators (P1-15, D-075): `uv run python -m app.cli <command>`.

- `bootstrap-admin`: the first super admin, and the first organization if there is none.
- `sync-permissions`: the permission catalogue follows the code.
- `create-bucket`: the private bucket files are kept in (D-092).
- `seed`: a labelled synthetic organization for development and demos; refused in production.

The CLI is a composition layer, like the app factory: it calls the modules' services with an
operator's access, so every business rule applies. No module imports it. Every command can be run
again safely: it does only what is still missing and says what it did.
"""
